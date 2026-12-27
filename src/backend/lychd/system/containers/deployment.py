"""Derive the managed containers from a loaded Codex.

build_deployment is the entry point. It adds a job that creates the database, PostgreSQL, a migration job,
Vessel, and one container per Soulstone rune.
"""

from pathlib import Path, PurePosixPath
from typing import Final

from lychd.config.codex import Codex
from lychd.config.constants import APP_NAME, POSTGRES_ALIAS, VESSEL_ALIAS
from lychd.config.db import DatabaseSettings
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.server import ServerSettings
from lychd.config.settings import SettingsDocument
from lychd.system.constants import PATH_POSTGRES_DATA_DIR
from lychd.system.containers.definitions import (
    ContainerService,
    Deployment,
    DeploymentError,
    Mount,
    PublishedPort,
    SecretFile,
)
from lychd.system.paths import SystemPaths

NETWORK: Final = APP_NAME
VESSEL_ID: Final = f"{APP_NAME}-vessel"
POSTGRES_ID: Final = f"{APP_NAME}-postgres"
PROVISION_ID: Final = f"{APP_NAME}-provision"
MIGRATE_ID: Final = f"{APP_NAME}-migrate"
# These names are a proposal. The Vessel image must use the same ones (#19), and roles.sql repeats the last four.
MIGRATE_COMMAND: Final = (APP_NAME, "db", "prepare")
OWNER_ROLE: Final = "lychd_owner"
OWNER_SECRET: Final = "lychd_db_owner_password"  # noqa: S105 - a name
RUNTIME_ROLE: Final = "lychd_runtime"
RUNTIME_SECRET: Final = "lychd_db_runtime_password"  # noqa: S105 - a name
POSTGRES_PORT: Final = 5432
POSTGRES_DATA: Final = "/var/lib/postgresql"
# Images before PostgreSQL 18 declare a volume at <mount>/data, which would hide the host folder and be
# deleted with the container. A fixed subdirectory keeps the cluster on the host with every version.
POSTGRES_CLUSTER: Final = f"{POSTGRES_DATA}/cluster"
# A new cluster gets its final name only once it is complete, so an interrupted job can simply run again.
UNFINISHED_CLUSTER: Final = f"{POSTGRES_CLUSTER}.new"
ROLES_SCRIPT: Final = Path(__file__).with_name("roles.sql")
# The official images run the scripts in this folder once, on a new cluster.
ROLES_TARGET: Final = "/docker-entrypoint-initdb.d/lychd-roles.sql"
PROVISION_COMMAND: Final = (
    "bash",
    "-c",
    f'rm -rf "$PGDATA" && docker-ensure-initdb.sh && mv -T "$PGDATA" {POSTGRES_CLUSTER}',
)
# The postgres user in the official PostgreSQL images. Mapping the operator to it keeps the
# database files owned by the operator on the host, where install, snapshots and uninstall see them.
POSTGRES_UID: Final = 999
# Vessel resolves the Codex from XDG_CONFIG_HOME, so the host Codex is mounted at <this>/lychd.
CONTAINER_CONFIG_HOME: Final = "/config"
# Inside its own network namespace, a container must listen on its interface to be reachable.
CONTAINER_LISTEN_HOST: Final = "0.0.0.0"  # noqa: S104
MODELS_TARGET: Final = "/models"
# Addresses that mean the PostgreSQL container, as seen from the host or from another container.
LOCAL_HOSTS: Final = frozenset({"localhost", "127.0.0.1", "::1", POSTGRES_ALIAS})
# Over TCP, because the temporary server that prepares a new database listens only on a socket.
POSTGRES_READY: Final = 'pg_isready -q -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
# The supervisor gives the Ghoul 30 seconds and then HTTP 10. Podman alone would kill both after 10.
# systemd gives up after 90 seconds by default, so this stays below that.
VESSEL_STOP_SECONDS: Final = 50


def _vessel_ready(port: int) -> str:
    """Build the command that checks inside the container whether Vessel serves HTTP.

    It asks /health and not /health/ready, which also fails while the Ghoul is down. systemd would then stop a
    Vessel that still serves. The schema needs no check here, because Vessel verifies it before it serves HTTP.

    Args:
        port (int): Port Vessel listens on.

    Returns:
        str: Shell command. It uses Python because the image has no curl.
    """
    return (
        'python -c "import http.client, sys; '
        f"c = http.client.HTTPConnection('127.0.0.1', {port}, timeout=5); "
        "c.request('GET', '/health'); sys.exit(c.getresponse().status != 200)\""
    )


def soulstone_id(name: str) -> str:
    """Build the service ID of a Soulstone.

    Args:
        name (str): Validated Soulstone name.

    Returns:
        str: The stable service ID.
    """
    return f"{APP_NAME}-soulstone-{name}"


def build_deployment(codex: Codex, paths: SystemPaths) -> Deployment:
    """Describe every managed container declared by the Codex.

    Args:
        codex (Codex): Validated settings and runes.
        paths (SystemPaths): Host directories. Vessel mounts the configuration directory.

    Returns:
        Deployment: The services in start order, with notes for the operator.

    Raises:
        DeploymentError: The Codex asks for a database other than the PostgreSQL that bind runs, or
            gives two containers the same database role or secret.
    """
    settings = codex.settings
    database = settings.server.database
    if problems := _other_database(database) + _shared_access(settings.server):
        raise DeploymentError(problems)

    data_dir = paths.data / PATH_POSTGRES_DATA_DIR
    services = [
        _provision(database, data_dir),
        _postgres(database, data_dir),
        _migrate(settings, paths),
        _vessel(settings, paths),
    ]
    notes: list[str] = []
    if not data_dir.is_dir():
        notes.append(f"{data_dir} does not exist yet. Run lychd install before starting PostgreSQL.")

    services.extend(
        _soulstone(rune, soulstone_mounts(rune, settings.lychd.models_dir)) for rune in codex.runes_of(SoulstoneConfig)
    )
    notes.extend(
        f"{service.id}: image {service.image} is not pinned by digest (@sha256:...)."
        for service in services
        # bind pins local images itself, and the one-shot jobs share an image with a service listed here.
        if not (service.local_image or service.one_shot or "@sha256:" in service.image)
    )
    return Deployment(NETWORK, (), tuple(services), tuple(notes))


def _other_database(database: DatabaseSettings) -> list[str]:
    """Find settings that point Vessel away from the PostgreSQL container.

    Ignoring them would start Vessel on an empty database without a word.

    Args:
        database (DatabaseSettings): The [server.database] table.

    Returns:
        list[str]: One message per setting.
    """
    advice = "lychd bind always runs PostgreSQL itself. Remove this setting."
    problems: list[str] = []
    if database.profile == "memory":
        problems.append(f"lychd.toml: server.database.profile: {advice}")
    if database.host not in LOCAL_HOSTS:
        problems.append(f"lychd.toml: server.database.host: {database.host!r} is another server. {advice}")
    return problems


def _shared_access(server: ServerSettings) -> list[str]:
    """Find settings that would hand one container the access of another.

    Args:
        server (ServerSettings): The [server] table.

    Returns:
        list[str]: One message per setting.
    """
    problems: list[str] = []
    if server.database.user in {OWNER_ROLE, RUNTIME_ROLE}:
        problems.append(
            f"lychd.toml: server.database.user: {server.database.user!r} is reserved for a role with fewer rights."
        )
    taken = {OWNER_SECRET, RUNTIME_SECRET}
    for setting, name in (
        ("database.password_secret", server.database.password_secret),
        ("web.secret_key_secret", server.web.secret_key_secret),
    ):
        if name in taken:
            problems.append(f"lychd.toml: server.{setting}: {name!r} already holds another credential.")
        taken.add(name)
    return problems


def _provision(database: DatabaseSettings, data_dir: Path) -> ContainerService:
    """Describe the job that creates the database cluster and its roles.

    Nothing starts it automatically. It is the only container with the administrator password, and it
    does nothing once the cluster exists.

    Args:
        database (DatabaseSettings): Image, administrator role, database name and password secret.
        data_dir (Path): Host folder for the cluster.

    Returns:
        ContainerService: A one-shot container that runs before PostgreSQL.
    """
    password = SecretFile(database.password_secret)
    return ContainerService(
        id=PROVISION_ID,
        description="LychD database creation",
        image=database.image,
        args=PROVISION_COMMAND,
        mounts=(_cluster_mount(data_dir), Mount(str(ROLES_SCRIPT), ROLES_TARGET, ("ro",))),
        secrets=(password, SecretFile(OWNER_SECRET), SecretFile(RUNTIME_SECRET)),
        environment={
            "POSTGRES_USER": database.user,
            "POSTGRES_DB": database.database,
            "PGDATA": UNFINISHED_CLUSTER,
            "POSTGRES_PASSWORD_FILE": password.path,
        },
        keep_user=True,
        container_user=POSTGRES_UID,
        one_shot=True,
        done_path=_cluster_version(data_dir),
    )


def _cluster_mount(data_dir: Path) -> Mount:
    """Mount the folder that holds the cluster.

    Args:
        data_dir (Path): Host folder for the cluster.

    Returns:
        Mount: The folder where the PostgreSQL image keeps its data.
    """
    # Z gives the folder a private SELinux label; without SELinux it has no effect.
    return Mount(str(data_dir), POSTGRES_DATA, ("Z",))


def _cluster_version(data_dir: Path) -> str:
    """Locate the file that every finished cluster contains.

    Args:
        data_dir (Path): Host folder for the cluster.

    Returns:
        str: Host path of PostgreSQL's version file.
    """
    return str(data_dir / PurePosixPath(POSTGRES_CLUSTER).name / "PG_VERSION")


def _postgres(database: DatabaseSettings, data_dir: Path) -> ContainerService:
    """Describe the PostgreSQL container.

    It receives no password, because the cluster already stores its roles.

    Args:
        database (DatabaseSettings): Image, role, database name and host port.
        data_dir (Path): Host folder for the cluster, shared with a native PostgreSQL.

    Returns:
        ContainerService: PostgreSQL on the host data folder, published on host loopback.
    """
    return ContainerService(
        id=POSTGRES_ID,
        description="LychD PostgreSQL",
        image=database.image,
        ports=(PublishedPort(database.port, POSTGRES_PORT),),
        mounts=(_cluster_mount(data_dir),),
        environment={
            "POSTGRES_USER": database.user,
            "POSTGRES_DB": database.database,
            "PGDATA": POSTGRES_CLUSTER,
        },
        aliases=(POSTGRES_ALIAS,),
        keep_user=True,
        container_user=POSTGRES_UID,
        ready_command=POSTGRES_READY,
        after=(PROVISION_ID,),
        needs_path=_cluster_version(data_dir),
    )


def _codex_mount(paths: SystemPaths) -> Mount:
    """Mount the Codex read-only, the locked mode in the Configuration covenant.

    Args:
        paths (SystemPaths): Host directories, including the Codex.

    Returns:
        Mount: The Codex where Vessel's image looks for it.
    """
    return Mount(str(paths.config), f"{CONTAINER_CONFIG_HOME}/{APP_NAME}", ("ro",))


def _client_environment(role: str, secret: SecretFile) -> dict[str, str]:
    """Point Vessel's image at PostgreSQL with one role.

    host, port, user and password_secret in lychd.toml describe the administrator's access from the
    host. Environment variables override the file.

    Args:
        role (str): Role to connect as.
        secret (SecretFile): Mounted file with the role's password.

    Returns:
        dict[str, str]: Environment variables without any credential.
    """
    return {
        "XDG_CONFIG_HOME": CONTAINER_CONFIG_HOME,
        "SERVER__DATABASE__HOST": POSTGRES_ALIAS,
        "SERVER__DATABASE__PORT": str(POSTGRES_PORT),
        "SERVER__DATABASE__USER": role,
        "SERVER__DATABASE__PASSWORD_SECRET": secret.name,
    }


def _migrate(settings: SettingsDocument, paths: SystemPaths) -> ContainerService:
    """Describe the job that migrates the database.

    Nothing starts it automatically. Once the database exists, only this job needs the table owner's password.

    Args:
        settings (SettingsDocument): Supplies Vessel's image, which holds the migrations.
        paths (SystemPaths): Host directories, including the Codex.

    Returns:
        ContainerService: A one-shot container that needs PostgreSQL.
    """
    password = SecretFile(OWNER_SECRET)
    return ContainerService(
        id=MIGRATE_ID,
        description="LychD database migration",
        image=settings.server.web.image,
        local_image=True,
        args=MIGRATE_COMMAND,
        mounts=(_codex_mount(paths),),
        secrets=(password,),
        environment=_client_environment(OWNER_ROLE, password),
        keep_user=True,
        requires=(POSTGRES_ID,),
        one_shot=True,
    )


def _vessel(settings: SettingsDocument, paths: SystemPaths) -> ContainerService:
    """Describe Vessel's container.

    Library and work directories keep their host paths, so paths in lychd.toml mean the same thing inside.

    Args:
        settings (SettingsDocument): Server, database and workspace settings.
        paths (SystemPaths): Host directories, including the Codex.

    Returns:
        ContainerService: Vessel published on host loopback at server.port.
    """
    server = settings.server
    mounts = [_codex_mount(paths)]
    mounts.extend(Mount(str(path), str(path), ("ro",)) for path in settings.lychd.library_sources)
    mounts.extend(Mount(str(path), str(path)) for path in settings.lychd.work_sources)
    # The listener comes from Litestar's run command, which reads these variables, not [server].
    listener = {"LITESTAR_HOST": CONTAINER_LISTEN_HOST, "LITESTAR_PORT": str(server.port)}
    password = SecretFile(RUNTIME_SECRET)
    return ContainerService(
        id=VESSEL_ID,
        description="LychD Vessel",
        image=server.web.image,
        local_image=True,
        ports=(PublishedPort(server.port, server.port),),
        mounts=tuple(mounts),
        # Vessel finds the application key by the secret name in the mounted Codex.
        secrets=(SecretFile(server.web.secret_key_secret), password),
        environment=listener | _client_environment(RUNTIME_ROLE, password),
        aliases=(VESSEL_ALIAS,),
        keep_user=True,
        ready_command=_vessel_ready(server.port),
        stop_timeout=VESSEL_STOP_SECONDS,
        requires=(POSTGRES_ID,),
        after=(MIGRATE_ID,),
    )


def _soulstone(rune: SoulstoneConfig, mounts: tuple[Mount, ...]) -> ContainerService:
    """Describe one Soulstone's container.

    Args:
        rune (SoulstoneConfig): The Soulstone's rune.
        mounts (tuple[Mount, ...]): Parsed mounts from the rune or the defaults.

    Returns:
        ContainerService: The runtime, reachable on the network by the Soulstone's name.
    """
    ports = () if rune.port is None else (PublishedPort(rune.port, rune.container_port),)
    return ContainerService(
        id=soulstone_id(rune.name),
        description=f"LychD Soulstone {rune.name}",
        image=rune.image,
        args=tuple(rune.args),
        ports=ports,
        mounts=mounts,
        devices=tuple(rune.devices),
        aliases=(rune.name,),
        # keep-id breaks NVIDIA CDI device mounts in crun, and Soulstones only read their mounts.
        keep_user=False,
    )


def soulstone_mounts(rune: SoulstoneConfig, models_dir: Path) -> tuple[Mount, ...]:
    """Split a Soulstone's validated mounts, or mount the models directory by default.

    Args:
        rune (SoulstoneConfig): Rune whose mounts are host:container[:options] with absolute paths.
        models_dir (Path): Configured host directory of model files.

    Returns:
        tuple[Mount, ...]: Mounts in rune order.
    """
    if rune.mounts is None:
        # Quadlet uses forward slashes, even for a POSIX-style path loaded on Windows.
        return (Mount(models_dir.as_posix(), MODELS_TARGET, ("ro",)),)
    parts = (spec.split(":") for spec in rune.mounts)
    return tuple(
        Mount(host, target, tuple(options[0].split(",")) if options else ()) for host, target, *options in parts
    )
