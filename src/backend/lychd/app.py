"""Create the ASGI application for the lychd.app:create_app entry point."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lychd.server.core import AppInit, health

if TYPE_CHECKING:
    from pathlib import Path

    from litestar import Litestar

__all__ = ("AppInit", "create_app", "health")


def create_app(*, codex: Path | None = None) -> Litestar:
    """Load server settings and initialize the HTTP application.

    Args:
        codex (Path | None): The deployment's fixed absolute Codex root. None discovers the user's default.

    Returns:
        Litestar: The ASGI application configured from the selected lychd.toml.

    Raises:
        OSError: The settings file or an explicitly configured credential file cannot be read.
        tomllib.TOMLDecodeError: The settings file contains invalid TOML.
        pydantic.ValidationError: A loaded setting fails validation.
        ValueError: The Codex path or PostgreSQL connection settings are invalid.
    """
    from litestar import Litestar

    from lychd.config.settings import get_settings

    settings = get_settings(codex=codex)
    return Litestar(plugins=[AppInit(settings.server, paths=settings.mounts, execution=settings.execution)])
