"""Build Litestar CORS and CSRF middleware from web settings."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lychd.config.logging import build_structlog_config
from lychd.config.secret_files import SECRETS_DIR, MissingSecretError, read_secret_file

if TYPE_CHECKING:
    from pathlib import Path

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


def build_csrf_config(settings: WebSettings, secrets_dir: Path = SECRETS_DIR) -> CSRFConfig | None:
    """Configure CSRF when the application key file exists.

    The key comes from the secret file named by secret_key_secret and from nowhere else. A Vessel that
    lychd bind starts always has the file. Without it, as in a test or on a host, CSRF stays off.

    Args:
        settings (WebSettings): Name of the key file and the CSRF cookie options.
        secrets_dir (Path): Folder that holds the mounted secret files.

    Returns:
        CSRFConfig | None: Litestar configuration using the key and cookie options, or None when no key
            file exists.

    Raises:
        SecretFileError: The key file exists but is empty, too large, not UTF-8 or unreadable.
    """
    try:
        key = read_secret_file(settings.secret_key_secret, secrets_dir)
    except MissingSecretError:
        return None
    from litestar.config.csrf import CSRFConfig

    return CSRFConfig(secret=key, cookie_name=settings.csrf_cookie_name, cookie_secure=settings.csrf_cookie_secure)
