"""Verify which containers a Codex declares and how they are configured."""

from collections.abc import Mapping
from pathlib import Path, PureWindowsPath

import pytest
from pydantic import ValidationError

from lychd.config.codex import Codex
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.runes.base import RuneConfig
from lychd.config.settings import LychdSettings, SettingsDocument
from lychd.system.containers.definitions import Mount, PublishedPort, SecretEnv, SecretFile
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
    return Codex(document, {f"runes/animators/soulstones/{stem}.toml": rune for stem, rune in runes.items()})


@pytest.mark.unit
def test_defaults_declare_only_vessel() -> None:
    """Containerize Vessel by default with the Codex read-only and the API on host loopback."""
    deployment = build_deployment(_codex(), PATHS)

    (vessel,) = deployment.services
    assert vessel.id == "lychd-vessel"
    assert vessel.ports == (PublishedPort(7134, 7134),)
    assert vessel.mounts[0] == Mount(str(PATHS.config), "/config/lychd", ("ro",))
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
    assert postgres.mounts == (Mount(str(PATHS.data / "postgres" / "data"), "/var/lib/postgresql", ("Z",)),)
    assert postgres.environment["POSTGRES_PASSWORD_FILE"] == "/run/secrets/lychd_db_password"  # noqa: S105 - a path
    # Not <mount>/data, where images before PostgreSQL 18 put a volume of their own.
    assert postgres.environment["PGDATA"] == "/var/lib/postgresql/cluster"
    assert postgres.keep_user
    assert postgres.container_user == 999
    assert postgres.secrets == (SecretFile("lychd_db_password"),)
    assert SecretEnv("lychd_db_password", "SERVER__DATABASE__PASSWORD") in vessel.secrets
    assert deployment.volumes == ()
    assert any(note.endswith("Run lychd install before starting PostgreSQL.") for note in deployment.notes)


@pytest.mark.unit
def test_external_postgres_password_reaches_container_vessel_as_a_secret() -> None:
    """Keep an external server's password out of the Codex by handing Vessel the secret."""
    settings = {"server": {"database": {"host": "host.containers.internal", "password_secret": "pg_pass"}}}

    (vessel,) = build_deployment(_codex(settings), PATHS).services

    assert SecretEnv("pg_pass", "SERVER__DATABASE__PASSWORD") in vessel.secrets


@pytest.mark.unit
def test_database_url_needs_no_password_secret() -> None:
    """Leave the credentials to a configured URL and declare no password secret."""
    settings = {"server": {"database": {"url": "postgresql://lich@db.example/lychd"}}}

    (vessel,) = build_deployment(_codex(settings), PATHS).services

    assert vessel.secrets == (SecretEnv("lychd_app_secret_key", "SERVER__WEB__SECRET_KEY"),)


@pytest.mark.unit
@pytest.mark.parametrize(
    "connection",
    [{"url": "postgresql://lich@db.example/lychd"}, {"profile": "memory"}],
)
def test_managed_postgres_does_not_force_a_vessel_password(connection: dict[str, str]) -> None:
    """Supply PostgreSQL's own password without injecting it into Vessel unnecessarily.

    Args:
        connection (dict[str, str]): Vessel connection mode that does not use password fields.
    """
    settings = {"server": {"database": {"managed": True, "host": "postgres", **connection}}}

    postgres, vessel = build_deployment(_codex(settings), PATHS).services

    assert postgres.secrets == (SecretFile("lychd_db_password"),)
    assert vessel.secrets == (SecretEnv("lychd_app_secret_key", "SERVER__WEB__SECRET_KEY"),)


@pytest.mark.unit
@pytest.mark.parametrize("address", [{}, {"host": "127.0.0.1", "port": 15432}, {"host": "postgres", "port": 15432}])
def test_container_vessel_reaches_managed_postgres_on_the_network(address: dict[str, object]) -> None:
    """Connect by alias and internal port, whatever address the host uses.

    Args:
        address (dict[str, object]): Host address of PostgreSQL in lychd.toml.
    """
    settings = {"server": {"database": {"managed": True, **address}}}

    postgres, vessel = build_deployment(_codex(settings), PATHS).services

    assert postgres.ports == (PublishedPort(int(str(address.get("port", 5432))), 5432),)
    assert vessel.environment["SERVER__DATABASE__HOST"] in postgres.aliases
    assert vessel.environment["SERVER__DATABASE__PORT"] == "5432"


@pytest.mark.unit
def test_external_postgres_address_is_not_overridden() -> None:
    """Leave an operator-managed server's address to lychd.toml."""
    settings = {"server": {"database": {"host": "db.example", "port": 6000}}}

    (vessel,) = build_deployment(_codex(settings), PATHS).services

    assert not any(name.startswith("SERVER__DATABASE__") for name in vessel.environment)


@pytest.mark.unit
def test_soulstones_with_and_without_images() -> None:
    """Containerize Soulstones that name an image, using the default mounts, and leave native ones to Reactor."""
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
    assert deployment.notes == ()


@pytest.mark.unit
def test_posix_model_mount_works_after_windows_path_parsing() -> None:
    """Keep an explicit POSIX model directory usable in a Quadlet on Windows."""
    settings = SettingsDocument(lychd=LychdSettings.model_construct(models_dir=PureWindowsPath("/srv/models")))
    codex = Codex(settings, {"qwen": SoulstoneConfig(name="qwen", image=PINNED)})

    assert build_deployment(codex, PATHS).services[-1].mounts == (Mount("/srv/models", "/models", ("ro",)),)


@pytest.mark.unit
@pytest.mark.parametrize("settings", [{}, {"lychd": {"models_dir": "~/models"}}], ids=["default", "explicit"])
def test_models_directory_may_be_under_home(settings: dict[str, object]) -> None:
    """Keep ~ for the writer to translate, both by default and when the operator types it.

    Args:
        settings (dict[str, object]): lychd.toml data.
    """
    rune = SoulstoneConfig(name="qwen", image=PINNED)

    *_, soulstone = build_deployment(_codex(settings, qwen=rune), PATHS).services

    assert soulstone.mounts == (Mount("~/models", "/models", ("ro",)),)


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
    """Reject a specification that cannot be mounted when the rune is read.

    Args:
        mount (str): Invalid specification.
        reason (str): Expected part of the message.
    """
    with pytest.raises(ValidationError, match=reason):
        SoulstoneConfig(name="qwen", image=PINNED, mounts=[mount])


@pytest.mark.unit
def test_rune_mounts_replace_the_default() -> None:
    """Split host, container path and options of each specification."""
    rune = SoulstoneConfig(name="qwen", image=PINNED, mounts=["/a:/b", "/c:/d:ro,z"])

    service = build_deployment(_codex({"server": {"container": False}}, qwen=rune), PATHS).services[0]

    assert service.mounts == (Mount("/a", "/b"), Mount("/c", "/d", ("ro", "z")))


@pytest.mark.unit
@pytest.mark.parametrize("name", ["vessel", "postgres"])
def test_soulstones_cannot_take_service_aliases(name: str) -> None:
    """Keep Vessel and PostgreSQL reachable by their own names on the network.

    Args:
        name (str): Alias of another LychD service.
    """
    with pytest.raises(ValidationError, match="is reserved"):
        SoulstoneConfig(name=name)
