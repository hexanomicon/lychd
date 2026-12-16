"""TOML rune settings for local Soulstones and remote Portals."""

from pathlib import PurePosixPath
from typing import Annotated

from pydantic import AnyHttpUrl, Field, field_validator

from lychd.config.constants import RESERVED_ALIASES
from lychd.config.runes.base import RuneConfig
from lychd.config.unique import ANIMATOR_NAME


class AnimatorConfig(RuneConfig):
    """Shared rune fields for naming and addressing an animator."""

    name: Annotated[str, ANIMATOR_NAME] = Field(
        min_length=1,
        max_length=48,
        # The name becomes part of a service ID and a unit file name on every service manager.
        pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$",
        description="Unique name of the animator: lowercase letters, digits and single hyphens.",
    )
    description: str = Field(default="", description="Short text shown to the operator.")
    base_url: AnyHttpUrl | None = Field(default=None, description="Root URL for requests to the animator's API.")


# --8<-- [start:soulstone-rune]
class SoulstoneConfig(AnimatorConfig):
    """A locally managed runtime, its model location, and how its container runs."""

    runtime: str = Field(default="generic", min_length=1, description="Model server program, such as llama.cpp.")
    model_path: str | None = Field(default=None, description="Model file or directory, as seen by the runtime.")
    port: int | None = Field(
        default=None, ge=1, le=65535, description="Host loopback port for the model API. Unset publishes no port."
    )
    image: str | None = Field(
        default=None,
        min_length=1,
        description="Container image for the runtime, pinned by digest. Unset runs the Soulstone natively.",
    )
    args: list[str] = Field(default_factory=list, description="Arguments passed to the container's entry point.")
    container_port: int = Field(
        default=8000, ge=1, le=65535, description="Port the model API listens on inside the container."
    )
    mounts: list[str] | None = Field(
        default=None,
        description="Mounts as host:container[:options]. Unset mounts lychd.models_dir read-only at /models.",
    )
    devices: list[str] = Field(
        default_factory=list,
        description="Host devices for the container, such as /dev/dri or a CDI name like nvidia.com/gpu=all.",
    )

    # --8<-- [end:soulstone-rune]

    @field_validator("name")
    @classmethod
    def check_alias(cls, value: str) -> str:
        """Keep names that other LychD containers answer to on the shared network.

        Args:
            value (str): Soulstone name, which becomes its network alias.

        Returns:
            str: The unchanged name.

        Raises:
            ValueError: The name belongs to Vessel or PostgreSQL.
        """
        if value in RESERVED_ALIASES:
            message = f"{value!r} is reserved for another LychD service on the container network"
            raise ValueError(message)
        return value

    @field_validator("mounts")
    @classmethod
    def check_mounts(cls, value: list[str] | None) -> list[str] | None:
        """Require host:container[:options] with absolute paths.

        Args:
            value (list[str] | None): Mount specifications, or None for the default mount.

        Returns:
            list[str] | None: The unchanged specifications.

        Raises:
            ValueError: Lists every malformed specification.
        """
        problems: list[str] = []
        for spec in value or ():
            host, _, rest = spec.partition(":")
            target, _, options = rest.partition(":")
            if not host or not target or ":" in options:
                problems.append(f"mount {spec!r} is not host:container[:options]")
            elif not PurePosixPath(host).is_absolute() or not PurePosixPath(target).is_absolute():
                problems.append(f"mount {spec!r} needs absolute host and container paths")
        if problems:
            raise ValueError("; ".join(problems))
        return value


class PortalConfig(AnimatorConfig):
    """A remote provider and the name of its optional credential."""

    provider_name: str = Field(min_length=1, description="Provider that serves the remote API, such as openai.")
    api_key_secret_name: str | None = Field(
        default=None, description="Name of the stored secret containing the provider's API key."
    )
