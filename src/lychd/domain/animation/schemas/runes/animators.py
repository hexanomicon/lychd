"""Common configuration fields for local and remote animators."""

from pydantic import AnyHttpUrl, Field

from lychd.config.runes.base import RuneConfig


class AnimatorConfig(RuneConfig):
    name: str = Field(min_length=1)
    description: str = ""
    base_url: AnyHttpUrl | None = None


class SoulstoneConfig(AnimatorConfig):
    """A locally managed runtime and its optional model location."""

    runtime: str = Field(default="generic", min_length=1)
    model_path: str | None = None
    port: int | None = Field(default=None, ge=1, le=65535)


class PortalConfig(AnimatorConfig):
    """A remote provider and the name of its optional credential."""

    provider_name: str = Field(min_length=1)
    api_key_secret_name: str | None = None
