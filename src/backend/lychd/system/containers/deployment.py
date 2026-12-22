"""Derive the managed containers from a loaded Codex.

build_deployment is the entry point. It adds Vessel when server.container is set, PostgreSQL when
server.database.managed is set, and one container per Soulstone rune that names an image.
"""

from pathlib import Path
from typing import Final

from lychd.config.codex import Codex
from lychd.config.constants import APP_NAME, POSTGRES_ALIAS, VESSEL_ALIAS
from lychd.config.db import DatabaseSettings
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.settings import SettingsDocument
from lychd.system.constants import PATH_POSTGRES_DATA_DIR
from lychd.system.containers.definitions import (
    ContainerService,
    Deployment,
    Mount,
    PublishedPort,
    SecretEnv,
    SecretFile,
)
from lychd.system.paths import SystemPaths

NETWORK: Final = APP_NAME
VESSEL_ID: Final = f"{APP_NAME}-vessel"
POSTGRES_ID: Final = f"{APP_NAME}-postgres"
POSTGRES_PORT: Final = 5432
POSTGRES_DATA: Final = "/var/lib/postgresql"
# Images before PostgreSQL 18 declare a volume at <mount>/data, which would hide the host folder and be
# deleted with the container. A fixed subdirectory keeps the cluster on the host with every version.
POSTGRES_CLUSTER: Final = f"{POSTGRES_DATA}/cluster"
# The postgres user in the official PostgreSQL images. Mapping the operator to it keeps the
# database files owned by the operator on the host, where install, snapshots and uninstall see them.
POSTGRES_UID: Final = 999
# Vessel resolves the Codex from XDG_CONFIG_HOME, so the host Codex is mounted at <this>/lychd.
CONTAINER_CONFIG_HOME: Final = "/config"
# Inside its own network namespace, a container must listen on its interface to be reachable.
CONTAINER_LISTEN_HOST: Final = "0.0.0.0"  # noqa: S104
MODELS_TARGET: Final = "/models"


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
    """
    notes: list[str] = []
    services: list[ContainerService] = []
    settings = codex.settings
    database = settings.server.database

    if database.managed:
        data_dir = paths.data / PATH_POSTGRES_DATA_DIR
        services.append(_postgres(database, data_dir))
        if not data_dir.is_dir():
            notes.append(f"{data_dir} does not exist yet. Run lychd install before starting PostgreSQL.")
    if settings.server.container:
        services.append(_vessel(settings, paths))

    for rune in codex.runes_of(SoulstoneConfig):
        # Reactor runs a Soulstone without an image natively.
        if rune.image is None:
            continue
        services.append(_soulstone(rune, rune.image, _mounts(rune, settings.lychd.models_dir)))

    notes.extend(
        f"{service.id}: image {service.image} is not pinned by digest (@sha256:...)."
        for service in services
        if "@sha256:" not in service.image
    )
    return Deployment(NETWORK, (), tuple(services), tuple(notes))


def _postgres(database: DatabaseSettings, data_dir: Path) -> ContainerService:
    """Describe the managed PostgreSQL container.

    Args:
        database (DatabaseSettings): Image, role, database name, password secret and host port.
        data_dir (Path): Host folder for the cluster, shared with a native PostgreSQL.

    Returns:
        ContainerService: PostgreSQL on the host data folder, published on host loopback.
    """
    password = SecretFile(database.password_secret)
    return ContainerService(
        id=POSTGRES_ID,
        description="LychD PostgreSQL",
        image=database.image,
        ports=(PublishedPort(database.port, POSTGRES_PORT),),
        # Z gives the folder a private SELinux label; without SELinux it has no effect.
        mounts=(Mount(str(data_dir), POSTGRES_DATA, ("Z",)),),
        secrets=(password,),
        environment={
            "POSTGRES_USER": database.user,
            "POSTGRES_DB": database.database,
            "PGDATA": POSTGRES_CLUSTER,
            "POSTGRES_PASSWORD_FILE": password.path,
        },
        aliases=(POSTGRES_ALIAS,),
        keep_user=True,
        container_user=POSTGRES_UID,
    )


def _vessel(settings: SettingsDocument, paths: SystemPaths) -> ContainerService:
    """Describe Vessel's container.

    The Codex is mounted read-only, the locked mode in the Configuration covenant. Library and work
    directories keep their host paths, so paths in lychd.toml mean the same thing inside.

    Args:
        settings (SettingsDocument): Server, database and workspace settings.
        paths (SystemPaths): Host directories, including the Codex.

    Returns:
        ContainerService: Vessel published on host loopback at server.port.
    """
    server = settings.server
    mounts = [Mount(str(paths.config), f"{CONTAINER_CONFIG_HOME}/{APP_NAME}", ("ro",))]
    mounts.extend(Mount(str(path), str(path), ("ro",)) for path in settings.lychd.library_sources)
    mounts.extend(Mount(str(path), str(path)) for path in settings.lychd.work_sources)
    secrets = [SecretEnv(server.web.secret_key_secret, "SERVER__WEB__SECRET_KEY")]
    # The listener comes from Litestar's run command, which reads these variables, not [server].
    environment = {
        "XDG_CONFIG_HOME": CONTAINER_CONFIG_HOME,
        "LITESTAR_HOST": CONTAINER_LISTEN_HOST,
        "LITESTAR_PORT": str(server.port),
    }
    # A URL carries its own credentials; otherwise the password stays out of the Codex in a secret.
    if server.database.uses_connection_fields:
        secrets.append(SecretEnv(server.database.password_secret, "SERVER__DATABASE__PASSWORD"))
        if server.database.managed:
            # host and port in lychd.toml are the address on the host. Containers reach PostgreSQL by
            # its alias and internal port instead, and environment variables override the file.
            environment["SERVER__DATABASE__HOST"] = POSTGRES_ALIAS
            environment["SERVER__DATABASE__PORT"] = str(POSTGRES_PORT)
    return ContainerService(
        id=VESSEL_ID,
        description="LychD Vessel",
        image=server.web.image,
        ports=(PublishedPort(server.port, server.port),),
        mounts=tuple(mounts),
        secrets=tuple(secrets),
        environment=environment,
        aliases=(VESSEL_ALIAS,),
        keep_user=True,
    )


def _soulstone(rune: SoulstoneConfig, image: str, mounts: tuple[Mount, ...]) -> ContainerService:
    """Describe one Soulstone's container.

    Args:
        rune (SoulstoneConfig): The Soulstone's rune.
        image (str): The rune's image, checked to be set.
        mounts (tuple[Mount, ...]): Parsed mounts from the rune or the defaults.

    Returns:
        ContainerService: The runtime, reachable on the network by the Soulstone's name.
    """
    ports = () if rune.port is None else (PublishedPort(rune.port, rune.container_port),)
    return ContainerService(
        id=soulstone_id(rune.name),
        description=f"LychD Soulstone {rune.name}",
        image=image,
        args=tuple(rune.args),
        ports=ports,
        mounts=mounts,
        devices=tuple(rune.devices),
        aliases=(rune.name,),
        # keep-id breaks NVIDIA CDI device mounts in crun, and Soulstones only read their mounts.
        keep_user=False,
    )


def _mounts(rune: SoulstoneConfig, models_dir: Path) -> tuple[Mount, ...]:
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
