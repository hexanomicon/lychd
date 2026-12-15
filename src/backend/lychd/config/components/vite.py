"""Validate settings for the Vite frontend development server."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from lychd.config.components.constants import DEFAULT_SERVER_HOST
from lychd.config.utils.unique import HOST_PORT


class ViteSettings(BaseModel):
    """Frontend development listener and static asset location."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    dev_mode: bool = False
    use_server_lifespan: bool = Field(
        default=True,
        description="Whether application startup and shutdown also manage the Vite development server.",
    )
    host: str = Field(default=DEFAULT_SERVER_HOST, min_length=1)
    port: Annotated[int, HOST_PORT] = Field(default=5173, ge=1, le=65535)
    hot_reload: bool = True
    asset_url: str = Field(
        default="/static/",
        min_length=1,
        description="URL prefix for frontend assets. A path beginning with a single slash selects local serving.",
    )

    @property
    def set_static_files(self) -> bool:
        """Check whether to serve assets locally.

        Returns:
            bool: True if the asset URL starts with `/` but not `//`.
        """
        return self.asset_url.startswith("/") and not self.asset_url.startswith("//")
