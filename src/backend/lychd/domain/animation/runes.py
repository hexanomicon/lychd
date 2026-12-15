"""TOML Rune schemas for managed Soulstones and independently operated Portals."""

from typing import Annotated

from pydantic import AnyHttpUrl, Field

from lychd.config.runes.base import RuneConfig
from lychd.config.utils.unique import HOST_PORT


class AnimatorConfig(RuneConfig):
    """Shared rune fields for naming and addressing an animator."""

    name: str = Field(min_length=1)
    description: str = ""
    base_url: AnyHttpUrl | None = Field(default=None, description="Root URL for requests to the animator's API.")


class SoulstoneConfig(AnimatorConfig):
    """A managed inference container and its optional model location."""

    runtime: str = Field(default="generic", min_length=1)
    model_path: str | None = None
    port: Annotated[int | None, HOST_PORT] = Field(default=None, ge=1, le=65535)


class PortalConfig(AnimatorConfig):
    """An external provider on this host or elsewhere and the name of its optional credential."""

    provider_name: str = Field(min_length=1)
    api_key_secret_name: str | None = Field(
        default=None, description="Name of the stored secret containing the provider's API key."
    )
