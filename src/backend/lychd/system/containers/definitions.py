"""Engine-neutral definitions of the containers LychD manages, and the interface writers implement."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from lychd.config.constants import APP_NAME, DEFAULT_SERVER_HOST

MANAGED_LABEL = ("app", APP_NAME)
"""Label on every generated resource, so status and uninstall can find them."""


class DeploymentError(ValueError):
    """The configuration cannot be turned into a working deployment.

    Attributes:
        problems (list[str]): One message per problem, naming the setting at fault.
    """

    def __init__(self, problems: list[str]) -> None:
        """Collect the problems found.

        Args:
            problems (list[str]): Messages naming the setting at fault.
        """
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class PublishedPort:
    """A container port reachable from the host.

    Attributes:
        host_port (int): Port on the host.
        container_port (int): Port inside the container.
        host_ip (str): Host address to listen on. Loopback keeps the service off the network.
    """

    host_port: int
    container_port: int
    host_ip: str = DEFAULT_SERVER_HOST


@dataclass(frozen=True)
class Mount:
    """A host path or named volume mounted into the container.

    Attributes:
        source (str): Absolute host path, or the name of a volume in Deployment.volumes.
        target (str): Absolute path inside the container.
        options (tuple[str, ...]): Mount options such as ro or z.
    """

    source: str
    target: str
    options: tuple[str, ...] = ()


@dataclass(frozen=True)
class SecretFile:
    """A secret from the engine's secret store, mounted as a file.

    Files are the only delivery, because an environment variable is visible to every child process.

    Attributes:
        name (str): Name of the stored secret.
    """

    name: str

    @property
    def path(self) -> str:
        """Locate the file inside the container.

        Returns:
            str: Podman's default path for a mounted secret.
        """
        return f"/run/secrets/{self.name}"


@dataclass(frozen=True)
class ContainerService:
    """One managed container and everything needed to start it.

    Attributes:
        id (str): Stable service ID, also the container name.
        description (str): What the service is, for the operator.
        image (str): Image reference, preferably pinned by digest.
        local_image (bool): The image is built on this machine. The engine must fail instead of downloading
            it when it is missing.
        args (tuple[str, ...]): Arguments passed to the image's entry point.
        ports (tuple[PublishedPort, ...]): Ports published on the host.
        mounts (tuple[Mount, ...]): Host paths and volumes mounted into the container.
        secrets (tuple[SecretFile, ...]): Secrets mounted as files.
        environment (Mapping[str, str]): Plain environment variables.
        devices (tuple[str, ...]): Host devices or CDI device names.
        aliases (tuple[str, ...]): Names other containers on the network use to reach it.
        keep_user (bool): Map the invoking user into the container, so files it writes to mounted
            host directories belong to that user on the host.
        container_user (int | None): With keep_user, the user and group ID the invoking user
            becomes inside the container. None keeps the invoking user's own IDs.
        ready_command (str | None): Shell command that succeeds inside the container once it accepts
            work. The service counts as started only then. None counts it as soon as it runs.
        stop_timeout (int | None): Seconds the container gets to stop by itself before the engine kills it.
            None keeps the engine's default.
        requires (tuple[str, ...]): IDs of services that must have started first. Starting this
            service starts them too, and stopping one of them stops this service.
        after (tuple[str, ...]): IDs of services to wait for if they are starting anyway. This service
            never starts them.
        one_shot (bool): The container does one job and exits. It runs once per start request, a
            failure is not retried, and the start request returns when the job ends.
        needs_path (str | None): Absolute host path that must exist. Without it, a start request fails
            before any container runs.
        done_path (str | None): Absolute host path that shows the work is already done. While it exists,
            a start request succeeds without running a container.
    """

    id: str
    description: str
    image: str
    local_image: bool = False
    args: tuple[str, ...] = ()
    ports: tuple[PublishedPort, ...] = ()
    mounts: tuple[Mount, ...] = ()
    secrets: tuple[SecretFile, ...] = ()
    environment: Mapping[str, str] = field(default_factory=dict[str, str])
    devices: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    keep_user: bool = False
    container_user: int | None = None
    ready_command: str | None = None
    stop_timeout: int | None = None
    requires: tuple[str, ...] = ()
    after: tuple[str, ...] = ()
    one_shot: bool = False
    needs_path: str | None = None
    done_path: str | None = None


@dataclass(frozen=True)
class Deployment:
    """All managed containers, the network they share, and the volumes they own.

    Attributes:
        network (str): Name of the network every service joins.
        volumes (tuple[str, ...]): Named volumes that services mount.
        services (tuple[ContainerService, ...]): Services in a stable order.
        notes (tuple[str, ...]): Warnings for the operator that do not stop the deployment.
    """

    network: str
    volumes: tuple[str, ...]
    services: tuple[ContainerService, ...]
    notes: tuple[str, ...] = ()


class DeploymentWriter(Protocol):
    """Render a deployment as the files one container engine or service manager reads."""

    @property
    def name(self) -> str:
        """Identify the output format.

        Returns:
            str: Short name used on the command line, such as quadlet.
        """
        ...

    def render(self, deployment: Deployment) -> dict[str, str]:
        """Render every file for the deployment.

        Args:
            deployment (Deployment): Services, network and volumes to write.

        Returns:
            dict[str, str]: File contents keyed by file name.

        Raises:
            DeploymentError: A setting cannot be expressed or enforced in this format.
        """
        ...
