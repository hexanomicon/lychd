"""Verify which containers a Codex declares and how they are configured."""

from collections.abc import Mapping
from pathlib import Path, PureWindowsPath

import pytest
from pydantic import ValidationError

from lychd.config.codex import Codex
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.runes.base import RuneConfig
from lychd.config.settings import LychdSettings, SettingsDocument
from lychd.system.containers.definitions import DeploymentError, Mount, PublishedPort, SecretFile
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
def test_defaults_declare_postgres_a_migration_job_and_vessel() -> None:
    """Run all three in containers, with the Codex read-only and the API on host loopback."""
    deployment = build_deployment(_codex(), PATHS)

    postgres, migrate, vessel = deployment.services
    assert (postgres.id, migrate.id, vessel.id) == ("lychd-postgres", "lychd-migrate", "lychd-vessel")
    assert vessel.ports == (PublishedPort(7134, 7134),)
    assert vessel.mounts[0] == Mount(str(PATHS.config), "/config/lychd", ("ro",))
    assert vessel.environment["LITESTAR_HOST"] == CONTAINER_LISTEN_HOST
    assert vessel.environment["LITESTAR_PORT"] == "7134"
    assert vessel.requires == ("lychd-postgres",)
    assert deployment.volumes == ()


@pytest.mark.unit
def test_postgres_keeps_its_data_and_password_out_of_the_container() -> None:
    """Store the cluster on the host, read the password from a file, and report readiness."""
    settings = {"server": {"database": {"port": 15432, "password_secret": "pg_pass"}}}

    deployment = build_deployment(_codex(settings), PATHS)

    postgres = deployment.services[0]
    assert postgres.ports == (PublishedPort(15432, 5432),)
    assert postgres.mounts == (Mount(str(PATHS.data / "postgres" / "data"), "/var/lib/postgresql", ("Z",)),)
    assert postgres.secrets == (SecretFile("pg_pass"),)
    assert postgres.environment["POSTGRES_PASSWORD_FILE"] == "/run/secrets/pg_pass"  # noqa: S105 - a path
    # Not <mount>/data, where images before PostgreSQL 18 put a volume of their own.
    assert postgres.environment["PGDATA"] == "/var/lib/postgresql/cluster"
    assert postgres.keep_user
    assert postgres.container_user == 999
    assert postgres.ready_command is not None
    assert "-h 127.0.0.1" in postgres.ready_command
    assert any(note.endswith("Run lychd install before starting PostgreSQL.") for note in deployment.notes)


@pytest.mark.unit
@pytest.mark.parametrize("address", [{}, {"host": "127.0.0.1", "port": 15432}, {"host": "postgres", "port": 15432}])
def test_containers_reach_postgres_on_the_network(address: dict[str, object]) -> None:
    """Connect by alias and internal port, whatever address the host uses.

    Args:
        address (dict[str, object]): Host address of PostgreSQL in lychd.toml.
    """
    postgres, *clients = build_deployment(_codex({"server": {"database": address}}), PATHS).services

    assert postgres.ports == (PublishedPort(int(str(address.get("port", 5432))), 5432),)
    assert len(clients) == 2
    for client in clients:
        assert client.environment["SERVER__DATABASE__HOST"] in postgres.aliases
        assert client.environment["SERVER__DATABASE__PORT"] == "5432"


@pytest.mark.unit
def test_each_container_gets_only_its_own_credentials() -> None:
    """Keep the administrator, table owner and runtime passwords in separate containers."""
    settings = {"server": {"database": {"password_secret": "admin"}, "web": {"secret_key_secret": "app"}}}
    qwen = SoulstoneConfig(name="qwen", image=PINNED)

    services = {service.id: service for service in build_deployment(_codex(settings, qwen=qwen), PATHS).services}

    assert {name: service.secrets for name, service in services.items()} == {
        "lychd-postgres": (SecretFile("admin"),),
        "lychd-migrate": (SecretFile("lychd_db_owner_password"),),
        "lychd-vessel": (SecretFile("app"), SecretFile("lychd_db_runtime_password")),
        "lychd-soulstone-qwen": (),
    }
    for name, role, secret in (
        ("lychd-migrate", "lychd_owner", "lychd_db_owner_password"),
        ("lychd-vessel", "lychd_runtime", "lychd_db_runtime_password"),
    ):
        # Without these, the image would use the administrator role named in the mounted lychd.toml.
        assert services[name].environment["SERVER__DATABASE__USER"] == role
        assert services[name].environment["SERVER__DATABASE__PASSWORD_SECRET"] == secret


@pytest.mark.unit
@pytest.mark.parametrize(
    ("server", "setting"),
    [
        ({"database": {"user": "lychd_runtime"}}, "database.user"),
        ({"database": {"user": "lychd_owner"}}, "database.user"),
        ({"database": {"password_secret": "lychd_db_runtime_password"}}, "database.password_secret"),
        ({"web": {"secret_key_secret": "lychd_db_owner_password"}}, "web.secret_key_secret"),
        ({"web": {"secret_key_secret": "lychd_db_password"}}, "web.secret_key_secret"),
    ],
)
def test_shared_access_is_rejected(server: dict[str, object], setting: str) -> None:
    """Refuse a role or secret that would give one container the access of another.

    Args:
        server (dict[str, object]): The [server] table.
        setting (str): Setting that the message names.
    """
    with pytest.raises(DeploymentError, match=rf"server\.{setting}: ") as error:
        build_deployment(_codex({"server": server}), PATHS)

    assert len(error.value.problems) == 1


@pytest.mark.unit
def test_migration_runs_only_on_request() -> None:
    """Run the job from Vessel's image after PostgreSQL, and let Vessel start without it."""
    postgres, migrate, vessel = build_deployment(_codex(), PATHS).services

    assert migrate.one_shot
    assert migrate.image == vessel.image
    assert migrate.requires == vessel.requires == (postgres.id,)
    assert vessel.after == (migrate.id,)
    assert migrate.ports == ()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("setting", "value"),
    [("url", "postgresql://lich:hidden@db.example/lychd"), ("profile", "memory"), ("host", "db.example")],
)
def test_other_databases_are_rejected(setting: str, value: str) -> None:
    """Refuse to replace the database an operator configured with a new, empty one.

    Args:
        setting (str): Setting in [server.database].
        value (str): Value that selects another database.
    """
    codex = _codex({"server": {"database": {setting: value}}})

    with pytest.raises(DeploymentError, match=rf"server\.database\.{setting}: ") as error:
        build_deployment(codex, PATHS)

    assert "hidden" not in str(error.value)


@pytest.mark.unit
def test_each_soulstone_gets_a_container() -> None:
    """Containerize a Soulstone, using the default mounts."""
    settings = {"lychd": {"models_dir": "/srv/models"}}
    qwen = SoulstoneConfig(name="qwen", image=PINNED, port=8100, args=["-m", "/models/q.gguf"], devices=["/dev/dri"])

    deployment = build_deployment(_codex(settings, qwen=qwen), PATHS)

    *_, service = deployment.services
    assert [item.id for item in deployment.services][-2:] == ["lychd-vessel", "lychd-soulstone-qwen"]
    assert service.ports == (PublishedPort(8100, 8000),)
    assert service.mounts == (Mount("/srv/models", "/models", ("ro",)),)
    assert service.args == ("-m", "/models/q.gguf")
    assert service.aliases == ("qwen",)
    assert not service.keep_user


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
def test_only_vessel_and_its_migration_use_a_local_image() -> None:
    """Fail on a missing Vessel image, and let Podman download PostgreSQL and the Soulstones."""
    deployment = build_deployment(_codex(qwen=SoulstoneConfig(name="qwen", image=PINNED)), PATHS)

    assert [service.id for service in deployment.services if service.local_image] == [
        "lychd-migrate",
        "lychd-vessel",
    ]


@pytest.mark.unit
def test_unpinned_images_are_noted() -> None:
    """Warn about each image without a digest, and not about the pinned one."""
    deployment = build_deployment(_codex(qwen=SoulstoneConfig(name="qwen", image=PINNED)), PATHS)

    assert [note for note in deployment.notes if "not pinned" in note] == [
        "lychd-postgres: image docker.io/pgvector/pgvector:pg19 is not pinned by digest (@sha256:...).",
        "lychd-migrate: image localhost/lychd:latest is not pinned by digest (@sha256:...).",
        "lychd-vessel: image localhost/lychd:latest is not pinned by digest (@sha256:...).",
    ]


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

    service = build_deployment(_codex({}, qwen=rune), PATHS).services[-1]

    assert service.mounts == (Mount("/a", "/b"), Mount("/c", "/d", ("ro", "z")))


@pytest.mark.unit
@pytest.mark.parametrize("name", ["vessel", "postgres"])
def test_soulstones_cannot_take_service_aliases(name: str) -> None:
    """Keep Vessel and PostgreSQL reachable by their own names on the network.

    Args:
        name (str): Alias of another LychD service.
    """
    with pytest.raises(ValidationError, match="is reserved"):
        SoulstoneConfig(name=name, image=PINNED)
