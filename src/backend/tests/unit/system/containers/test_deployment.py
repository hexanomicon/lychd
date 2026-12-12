"""Verify which containers a Codex declares and how they are configured."""

import re
from collections.abc import Mapping
from pathlib import Path

import pytest

from lychd.config.codex import Codex
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.runes.base import RuneConfig
from lychd.config.settings import SettingsDocument
from lychd.system.containers.definitions import DeploymentError, Mount, PublishedPort, SecretEnv
from lychd.system.containers.deployment import CONTAINER_LISTEN_HOST, build_deployment
from lychd.system.paths import SystemPaths

PATHS = SystemPaths(Path("/home/magus/.config/lychd"), Path("/home/magus/.local/share/lychd"), Path("/cache"))
PINNED = "example.org/runtime@sha256:0123"


def _codex(settings: Mapping[str, object] | None = None, **runes: RuneConfig) -> Codex:
    """Build a Codex from settings data and Soulstone runes.

    Args:
        settings (Mapping[str, object] | None): lychd.toml data, or None for defaults.
        **runes (RuneConfig): Runes keyed by file stem.

    Returns:
        Codex: The validated configuration.
    """
    document = SettingsDocument.model_validate(settings or {})
    return Codex(document, {f"runes/animator/soulstones/{stem}.toml": rune for stem, rune in runes.items()})


@pytest.mark.unit
def test_defaults_declare_only_vessel() -> None:
    """Containerize Vessel by default with the Codex read-only and the API on host loopback."""
    deployment = build_deployment(_codex(), PATHS)

    (vessel,) = deployment.services
    assert vessel.id == "lychd-vessel"
    assert vessel.ports == (PublishedPort(7134, 7134),)
    assert vessel.mounts[0] == Mount("/home/magus/.config/lychd", "/config/lychd", ("ro",))
    listener = {"LITESTAR_HOST": CONTAINER_LISTEN_HOST, "LITESTAR_PORT": "7134"}
    assert vessel.environment == {"XDG_CONFIG_HOME": "/config", **listener}
    assert vessel.secrets == (SecretEnv("lychd_app_secret_key", "SERVER__WEB__SECRET_KEY"),)
    assert deployment.volumes == ()


@pytest.mark.unit
def test_native_vessel_and_external_database_declare_nothing() -> None:
    """Generate no containers when the operator runs everything natively."""
    deployment = build_deployment(_codex({"server": {"container": False}}), PATHS)

    assert deployment.services == ()


@pytest.mark.unit
def test_managed_postgres_gets_volume_secret_and_vessel_password() -> None:
    """Run managed PostgreSQL on its own volume and hand Vessel the same password secret."""
    settings = {"server": {"database": {"managed": True, "host": "postgres", "port": 15432}}}

    deployment = build_deployment(_codex(settings), PATHS)

    postgres, vessel = deployment.services
    assert postgres.ports == (PublishedPort(15432, 5432),)
    assert postgres.mounts == (Mount("lychd-pgdata", "/var/lib/postgresql"),)
    assert postgres.secrets == (SecretEnv("lychd_db_password", "POSTGRES_PASSWORD"),)
    assert SecretEnv("lychd_db_password", "SERVER__DATABASE__PASSWORD") in vessel.secrets
    assert deployment.volumes == ("lychd-pgdata",)
    assert not any("server.database.host" in note for note in deployment.notes)


@pytest.mark.unit
def test_loopback_database_host_in_container_vessel_is_noted() -> None:
    """Warn that localhost inside Vessel's container cannot reach managed PostgreSQL."""
    deployment = build_deployment(_codex({"server": {"database": {"managed": True}}}), PATHS)

    assert any(note.startswith("server.database.host is localhost") for note in deployment.notes)


@pytest.mark.unit
def test_soulstones_with_and_without_images() -> None:
    """Containerize Soulstones that name an image, using the default mounts, and note the native ones."""
    settings = {"server": {"container": False}, "lychd": {"models_dir": "/srv/models"}}
    qwen = SoulstoneConfig(name="qwen", image=PINNED, port=8100, args=["-m", "/models/q.gguf"], devices=["/dev/dri"])
    native = SoulstoneConfig(name="native")

    deployment = build_deployment(_codex(settings, qwen=qwen, native=native), PATHS)

    (service,) = deployment.services
    assert service.id == "lychd-soulstone-qwen"
    assert service.ports == (PublishedPort(8100, 8000),)
    assert service.mounts == (Mount("/srv/models", "/models", ("ro",)),)
    assert service.args == ("-m", "/models/q.gguf")
    assert service.aliases == ("qwen",)
    assert not service.keep_user
    assert deployment.notes == (
        "runes/animator/soulstones/native.toml: no image, so the Soulstone runs natively and gets no container.",
    )


@pytest.mark.unit
def test_unpinned_images_are_noted() -> None:
    """Warn about every image without a digest."""
    deployment = build_deployment(_codex(), PATHS)

    assert deployment.notes == (
        "lychd-vessel: image ghcr.io/hexanomicon/lychd:latest is not pinned by digest (@sha256:...).",
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("mount", "reason"),
    [
        ("/models", "is not host:container"),
        ("models:/models", "needs absolute"),
        ("/a:/b:ro:z", "is not host:container"),
    ],
)
def test_invalid_mounts_are_rejected(mount: str, reason: str) -> None:
    """Name the rune and the specification that cannot be mounted.

    Args:
        mount (str): Invalid specification.
        reason (str): Expected part of the message.
    """
    rune = SoulstoneConfig(name="qwen", image=PINNED, mounts=[mount])

    with pytest.raises(DeploymentError, match=reason) as caught:
        build_deployment(_codex({"server": {"container": False}}, qwen=rune), PATHS)

    assert caught.value.problems[0].startswith("runes/animator/soulstones/qwen.toml: mount")


@pytest.mark.unit
def test_managed_postgres_port_conflict_is_rejected() -> None:
    """Catch the managed PostgreSQL port, which settings do not reserve, against a Soulstone."""
    settings = {"server": {"container": False, "database": {"managed": True, "port": 8100}}}
    rune = SoulstoneConfig(name="qwen", image=PINNED, port=8100)

    conflict = re.escape("127.0.0.1:8100 is published by lychd-postgres, lychd-soulstone-qwen")
    with pytest.raises(DeploymentError, match=conflict):
        build_deployment(_codex(settings, qwen=rune), PATHS)
