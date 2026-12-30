"""Create the ASGI application for the lychd.app:create_app entry point."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lychd.server.core import AppInit, health

if TYPE_CHECKING:
    from litestar import Litestar

__all__ = ("AppInit", "create_app", "health")


def create_app() -> Litestar:
    """Load server settings and initialize the HTTP application.

    Returns:
        Litestar: The ASGI application configured from the current user's file and process environment.

    Raises:
        OSError: The settings file cannot be read.
        tomllib.TOMLDecodeError: The settings file contains invalid TOML.
        pydantic.ValidationError: A loaded setting fails validation.
        ValueError: The configured database URL is invalid or uses an unsupported driver.
    """
    from litestar import Litestar

    from lychd.config.settings import LiveSettings

    live = LiveSettings()
    return Litestar(plugins=[AppInit(live.startup.server, paths=live.current, execution=live.startup.execution)])
