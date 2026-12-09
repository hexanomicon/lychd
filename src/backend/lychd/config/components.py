"""Build Litestar CORS and CSRF middleware from web settings."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lychd.config.logging import build_structlog_config

if TYPE_CHECKING:
    from litestar.config.cors import CORSConfig
    from litestar.config.csrf import CSRFConfig

    from lychd.config.server import WebSettings

__all__ = ("build_cors_config", "build_csrf_config", "build_structlog_config")


def build_cors_config(settings: WebSettings) -> CORSConfig:
    """Configure CORS from the allowed origins.

    Args:
        settings (WebSettings): Web settings containing the origin allowlist.

    Returns:
        CORSConfig: Litestar configuration using the configured origin allowlist.
    """
    from litestar.config.cors import CORSConfig

    return CORSConfig(allow_origins=settings.allowed_cors_origins)


def build_csrf_config(settings: WebSettings) -> CSRFConfig | None:
    """Configure CSRF when a secret key is available.

    Args:
        settings (WebSettings): Web settings containing the secret key and CSRF cookie options.

    Returns:
        CSRFConfig | None: Litestar configuration using the configured key and cookie options,
            or None when no key is set.
    """
    if settings.secret_key is None:
        return None
    from litestar.config.csrf import CSRFConfig

    return CSRFConfig(
        secret=settings.secret_key.get_secret_value(),
        cookie_name=settings.csrf_cookie_name,
        cookie_secure=settings.csrf_cookie_secure,
    )
