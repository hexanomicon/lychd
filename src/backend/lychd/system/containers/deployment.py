"""Derive the managed containers from a loaded Codex.

build_deployment is the entry point. It adds Vessel when server.container is set, PostgreSQL when
server.database.managed is set, and one container per Soulstone rune that names an image.
"""

from collections import defaultdict
from pathlib import PurePosixPath
from typing import Final

from lychd.config.codex import Codex
from lychd.config.constants import APP_NAME
from lychd.config.db import DatabaseSettings
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.settings import SettingsDocument
from lychd.system.containers.definitions import (
    ContainerService,
    Deployment,
    DeploymentError,
    Mount,
    PublishedPort,
    SecretEnv,
)
from lychd.system.paths import SystemPaths

NETWORK: Final = APP_NAME
VESSEL_ID: Final = f"{APP_NAME}-vessel"
POSTGRES_ID: Final = f"{APP_NAME}-postgres"
POSTGRES_VOLUME: Final = f"{APP_NAME}-pgdata"
POSTGRES_ALIAS: Final = "postgres"
POSTGRES_PORT: Final = 5432
# PostgreSQL 18 and later images keep version-specific data directories under this path.
POSTGRES_DATA: Final = "/var/lib/postgresql"
# Vessel resolves the Codex from XDG_CONFIG_HOME, so the host Codex is mounted at <this>/lychd.
CONTAINER_CONFIG_HOME: Final = "/config"
# Inside its own network namespace, a container must listen on its interface to be reachable.
CONTAINER_LISTEN_HOST: Final = "0.0.0.0"  # noqa: S104
LOOPBACK_HOSTS: Final = frozenset({"localhost", "127.0.0.1", "::1"})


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
        DeploymentError: A mount cannot be parsed, or two services publish the same host port.
    """
    problems: list[str] = []
    notes: list[str] = []
    services: list[ContainerService] = []
    volumes: list[str] = []
    settings = codex.settings
    database = settings.server.database

    if database.managed:
        services.append(_postgres(database))
        volumes.append(POSTGRES_VOLUME)
    if settings.server.container:
        services.append(_vessel(settings, paths))
        if database.managed and database.host in LOOPBACK_HOSTS:
            notes.append(
                f"server.database.host is {database.host}, which inside Vessel's container is the container itself. "
                f"Set host = {POSTGRES_ALIAS!r} and port = {POSTGRES_PORT} to reach managed PostgreSQL."
            )

    default_mounts = settings.lychd.default_soulstone_mounts
    for source, rune in codex.runes.items():
        if not isinstance(rune, SoulstoneConfig):
            continue
        if rune.image is None:
            notes.append(f"{source}: no image, so the Soulstone runs natively and gets no container.")
            continue
        mounts = _parse_mounts(rune.mounts if rune.mounts is not None else default_mounts, source, problems)
        services.append(_soulstone(rune, rune.image, mounts))

    notes.extend(
        f"{service.id}: image {service.image} is not pinned by digest (@sha256:...)."
        for service in services
        if "@sha256:" not in service.image
    )
    problems.extend(_port_conflicts(services))
    if problems:
        raise DeploymentError(problems)
    return Deployment(NETWORK, tuple(volumes), tuple(services), tuple(notes))


def _postgres(database: DatabaseSettings) -> ContainerService:
    """Describe the managed PostgreSQL container.

    Args:
        database (DatabaseSettings): Image, role, database name, password secret and host port.

    Returns:
        ContainerService: PostgreSQL on its own volume, published on host loopback.
    """
    return ContainerService(
        id=POSTGRES_ID,
        description="LychD PostgreSQL",
        image=database.image,
        ports=(PublishedPort(database.port, POSTGRES_PORT),),
        mounts=(Mount(POSTGRES_VOLUME, POSTGRES_DATA),),
        secrets=(SecretEnv(database.password_secret, "POSTGRES_PASSWORD"),),
        environment={"POSTGRES_USER": database.user, "POSTGRES_DB": database.database},
        aliases=(POSTGRES_ALIAS,),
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
    if server.database.managed:
        secrets.append(SecretEnv(server.database.password_secret, "SERVER__DATABASE__PASSWORD"))
    return ContainerService(
        id=VESSEL_ID,
        description="LychD Vessel",
        image=server.web.image,
        ports=(PublishedPort(server.port, server.port),),
        mounts=tuple(mounts),
        secrets=tuple(secrets),
        # The listener comes from Litestar's run command, which reads these variables, not [server].
        environment={
            "XDG_CONFIG_HOME": CONTAINER_CONFIG_HOME,
            "LITESTAR_HOST": CONTAINER_LISTEN_HOST,
            "LITESTAR_PORT": str(server.port),
        },
        aliases=("vessel",),
        keep_user=True,
    )


def _soulstone(rune: SoulstoneConfig, image: str, mounts: list[Mount]) -> ContainerService:
    """Describe one Soulstone's container.

    Args:
        rune (SoulstoneConfig): The Soulstone's rune.
        image (str): The rune's image, checked to be set.
        mounts (list[Mount]): Parsed mounts from the rune or the defaults.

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
        mounts=tuple(mounts),
        devices=tuple(rune.devices),
        aliases=(rune.name,),
        # keep-id breaks NVIDIA CDI device mounts in crun, and Soulstones only read their mounts.
        keep_user=False,
    )


def _parse_mounts(specs: list[str], source: str, problems: list[str]) -> list[Mount]:
    """Parse host:container[:options] mount specifications.

    Args:
        specs (list[str]): Specifications from a rune or lychd.toml.
        source (str): File the specifications came from, for messages.
        problems (list[str]): Receives a message for each invalid specification.

    Returns:
        list[Mount]: The valid mounts, in order.
    """
    mounts: list[Mount] = []
    for spec in specs:
        host, _, rest = spec.partition(":")
        target, _, options = rest.partition(":")
        if not host or not target or ":" in options:
            problems.append(f"{source}: mount {spec!r} is not host:container[:options]")
        elif not PurePosixPath(host).is_absolute() or not PurePosixPath(target).is_absolute():
            problems.append(f"{source}: mount {spec!r} needs absolute host and container paths")
        else:
            mounts.append(Mount(host, target, tuple(options.split(",")) if options else ()))
    return mounts


def _port_conflicts(services: list[ContainerService]) -> list[str]:
    """Find host ports published by more than one service.

    Settings and runes already reserve their own ports. This also covers the managed PostgreSQL
    port, which an external database does not reserve.

    Args:
        services (list[ContainerService]): Services to check.

    Returns:
        list[str]: One message per contested host address and port.
    """
    owners: defaultdict[tuple[str, int], list[str]] = defaultdict(list)
    for service in services:
        for port in service.ports:
            owners[port.host_ip, port.host_port].append(service.id)
    return [
        f"Host port {ip}:{port} is published by {', '.join(ids)}" for (ip, port), ids in owners.items() if len(ids) > 1
    ]
