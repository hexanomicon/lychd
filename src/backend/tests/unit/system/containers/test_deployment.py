"""Verify which containers a Codex declares and how they are configured."""

import sys
from collections.abc import Mapping
from pathlib import Path, PureWindowsPath
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from lychd.config.codex import Codex
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.runes.base import RuneConfig
from lychd.config.settings import LychdSettings, SettingsDocument
from lychd.system.containers.definitions import DeploymentError, Mount, PublishedPort, SecretFile
from lychd.system.containers.deployment import (
    CONTAINER_LISTEN_HOST,
    OWNER_ROLE,
    OWNER_SECRET,
    POSTGRES_READY,
    ROLES_SCRIPT,
    ROLES_TARGET,
    RUNTIME_ROLE,
    RUNTIME_SECRET,
    build_deployment,
)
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
def test_defaults_declare_postgres_vessel_and_their_jobs() -> None:
    """Run all four in containers, with the Codex read-only and the API on host loopback."""
    deployment = build_deployment(_codex(), PATHS)

    assert [service.id for service in deployment.services] == [
        "lychd-provision",
        "lychd-postgres",
        "lychd-migrate",
        "lychd-vessel",
    ]
    vessel = deployment.services[-1]
    assert vessel.ports == (PublishedPort(7134, 7134),)
    assert vessel.mounts[0] == Mount(str(PATHS.config), "/config/lychd", ("ro", "z"))
    assert vessel.environment["LITESTAR_HOST"] == CONTAINER_LISTEN_HOST
    assert vessel.environment["LITESTAR_PORT"] == "7134"
    assert vessel.requires == ("lychd-postgres",)
    assert deployment.volumes == ()


@pytest.mark.unit
def test_postgres_keeps_its_data_on_the_host() -> None:
    """Store the cluster on the host, receive no password, and report readiness."""
    settings = {"server": {"database": {"port": 15432}}}

    deployment = build_deployment(_codex(settings), PATHS)

    postgres = deployment.services[1]
    assert postgres.ports == (PublishedPort(15432, 5432),)
    assert postgres.mounts == (Mount(str(PATHS.data / "postgres" / "data"), "/var/lib/postgresql", ("Z",)),)
    assert postgres.secrets == ()
    # Not <mount>/data, where images before PostgreSQL 18 put a volume of their own.
    assert postgres.environment["PGDATA"] == "/var/lib/postgresql/cluster"
    assert postgres.keep_user
    assert postgres.container_user == 999
    assert postgres.ready_command is not None
    assert "-h 127.0.0.1" in postgres.ready_command
    assert any(note.endswith("Run lychd install before starting PostgreSQL.") for note in deployment.notes)


@pytest.mark.unit
def test_missing_codex_folder_is_reported(tmp_path: Path) -> None:
    """Warn that Vessel cannot start, but only while the folder it mounts is missing.

    Args:
        tmp_path (Path): Stands in for the operator's folders.
    """
    paths = SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    warning = f"{paths.config} does not exist yet. Run lychd install before starting Vessel."

    assert warning in build_deployment(_codex(), paths).notes
    paths.config.mkdir()
    assert warning not in build_deployment(_codex(), paths).notes


@pytest.mark.unit
def test_database_is_created_once_before_postgres_starts() -> None:
    """Give the passwords to a job that runs only while the cluster is missing."""
    settings = {"server": {"database": {"password_secret": "pg_pass"}}}

    provision, postgres, *_ = build_deployment(_codex(settings), PATHS).services

    assert provision.one_shot
    assert provision.image == postgres.image
    assert provision.environment["POSTGRES_PASSWORD_FILE"] == "/run/secrets/pg_pass"  # noqa: S105 - a path
    # An interrupted job must not leave a cluster that PostgreSQL would start.
    assert provision.environment["PGDATA"] != postgres.environment["PGDATA"]
    assert postgres.environment["PGDATA"] in provision.args[-1]
    version = str(PATHS.data / "postgres" / "data" / "cluster" / "PG_VERSION")
    assert provision.done_path == postgres.needs_path == version
    assert postgres.after == (provision.id,)
    assert postgres.requires == ()


@pytest.mark.unit
def test_role_script_uses_the_names_the_containers_use() -> None:
    """Create the roles that Vessel and its migration connect as, with the passwords they read."""
    script = ROLES_SCRIPT.read_text(encoding="utf-8")

    for role, secret in ((OWNER_ROLE, OWNER_SECRET), (RUNTIME_ROLE, RUNTIME_SECRET)):
        assert f"CREATE ROLE {role} LOGIN" in script
        assert f"`cat {SecretFile(secret).path}`" in script


@pytest.mark.unit
def test_ready_command_survives_quadlet() -> None:
    """End with an unquoted word, because Quadlet in Podman 5.8 drops a closing quote."""
    assert POSTGRES_READY[-1] not in "\"'"


@pytest.mark.unit
@pytest.mark.skipif(sys.platform == "win32", reason="needs POSIX file owners")
@pytest.mark.parametrize(("owned", "options"), [(True, ("ro", "z")), (False, ("ro",))])
def test_roles_script_is_relabelled_only_by_its_owner(
    monkeypatch: pytest.MonkeyPatch, options: tuple[str, ...], *, owned: bool
) -> None:
    """Relabel a script in the user's installation, but not in a system-wide one, where Podman would fail.

    Args:
        monkeypatch (pytest.MonkeyPatch): Simulates the current user.
        options (tuple[str, ...]): Expected mount options.
        owned (bool): Whether the script belongs to the current user.
    """
    owner = ROLES_SCRIPT.stat().st_uid
    monkeypatch.setattr("os.getuid", Mock(return_value=owner if owned else owner + 1))
    provision = build_deployment(_codex(), PATHS).services[0]
    assert provision.mounts[1] == Mount(str(ROLES_SCRIPT), ROLES_TARGET, options)


@pytest.mark.unit
def test_provisioning_creates_pgvector() -> None:
    """Create the extension as the administrator, because the table owner is not allowed to."""
    assert "CREATE EXTENSION vector;" in ROLES_SCRIPT.read_text(encoding="utf-8").splitlines()


@pytest.mark.unit
@pytest.mark.parametrize("address", [{}, {"host": "127.0.0.1", "port": 15432}, {"host": "postgres", "port": 15432}])
def test_containers_reach_postgres_on_the_network(address: dict[str, object]) -> None:
    """Connect by alias and internal port, whatever address the host uses.

    Args:
        address (dict[str, object]): Host address of PostgreSQL in lychd.toml.
    """
    _provision, postgres, *clients = build_deployment(_codex({"server": {"database": address}}), PATHS).services

    assert postgres.ports == (PublishedPort(int(str(address.get("port", 5432))), 5432),)
    assert len(clients) == 2
    for client in clients:
        assert client.environment["SERVER__DATABASE__HOST"] in postgres.aliases
        assert client.environment["SERVER__DATABASE__PORT"] == "5432"


@pytest.mark.unit
def test_each_container_gets_only_its_own_credentials() -> None:
    """Leave each long-running container with only the passwords it uses."""
    settings = {"server": {"database": {"password_secret": "admin"}, "web": {"secret_key_secret": "app"}}}
    qwen = SoulstoneConfig(name="qwen", image=PINNED)

    services = {service.id: service for service in build_deployment(_codex(settings, qwen=qwen), PATHS).services}

    assert {name: service.secrets for name, service in services.items()} == {
        "lychd-provision": (
            SecretFile("admin"),
            SecretFile("lychd_db_owner_password"),
            SecretFile("lychd_db_runtime_password"),
        ),
        "lychd-postgres": (),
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
    _provision, postgres, migrate, vessel = build_deployment(_codex(), PATHS).services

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
    """Warn once about each downloaded image without a digest. bind pins the local one itself."""
    deployment = build_deployment(_codex(qwen=SoulstoneConfig(name="qwen", image=PINNED)), PATHS)

    assert [note for note in deployment.notes if "not pinned" in note] == [
        "lychd-postgres: image docker.io/pgvector/pgvector:pg19 is not pinned by digest (@sha256:...).",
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
