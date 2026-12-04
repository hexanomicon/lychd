"""Translate server settings into Litestar middleware and logging configuration."""

import json
import logging
import sys

import structlog
from litestar.config.cors import CORSConfig
from litestar.config.csrf import CSRFConfig
from litestar.logging.config import (
    LoggingConfig,
    StructLoggingConfig,
    default_structlog_processors,
    default_structlog_standard_lib_processors,
)
from litestar.middleware.logging import LoggingMiddlewareConfig
from litestar.plugins.structlog import StructlogConfig
from structlog.dev import ConsoleRenderer, RichTracebackFormatter

from lychd.config.server import LoggingSettings, WebSettings


def build_cors_config(settings: WebSettings) -> CORSConfig:
    """Configure CORS from the allowed origins.

    Args:
        settings: Web settings containing the origin allowlist.

    Returns:
        The Litestar CORS configuration.
    """
    return CORSConfig(allow_origins=settings.allowed_cors_origins)


def build_csrf_config(settings: WebSettings) -> CSRFConfig | None:
    """Configure CSRF when a secret key is available.

    Args:
        settings: Web settings containing the key and cookie options.

    Returns:
        The Litestar CSRF configuration, or None without a key.
    """
    if settings.secret_key is None:
        return None
    return CSRFConfig(
        secret=settings.secret_key.get_secret_value(),
        cookie_name=settings.csrf_cookie_name,
        cookie_secure=settings.csrf_cookie_secure,
    )


def build_structlog_config(settings: LoggingSettings) -> StructlogConfig:
    """Build the HTTP logging plugin configuration.

    Args:
        settings: Log levels, format override, and request and response fields.

    Returns:
        Plugin settings using JSON by default when neither stream is a terminal.
    """
    is_tty = sys.stderr.isatty() or sys.stdout.isatty()
    as_json = settings.json_format if settings.json_format is not None else not is_tty
    return StructlogConfig(
        structlog_logging_config=_build_logging_config(settings, as_json=as_json),
        middleware_logging_config=LoggingMiddlewareConfig(
            request_log_fields=settings.request_fields,
            response_log_fields=settings.response_fields,
        ),
    )


def _build_logging_config(settings: LoggingSettings, *, as_json: bool) -> StructLoggingConfig:
    """Build the shared structlog and standard-library logging configuration.

    Args:
        settings: Root and dependency log levels.
        as_json: Whether to render records as JSON instead of terminal text.

    Returns:
        The logging configuration for both loggers, routed to stderr.
    """
    processors = default_structlog_processors(as_json=as_json, json_serializer=json.dumps)
    stdlib_processors = default_structlog_standard_lib_processors(as_json=as_json)
    if as_json:
        processors.insert(-1, structlog.processors.EventRenamer("message"))
        stdlib_processors[-1:-1] = [
            structlog.processors.format_exc_info,
            structlog.processors.EventRenamer("message"),
        ]
    else:
        renderer = ConsoleRenderer(
            colors=sys.stderr.isatty(),
            exception_formatter=RichTracebackFormatter(max_frames=1, show_locals=False, width=80),
        )
        processors[-1] = renderer
        stdlib_processors[-1] = renderer

    levels = {
        "_granian": settings.granian_level,
        "granian.access": settings.granian_level,
        "saq": settings.saq_level,
        "sqlalchemy.engine": max(logging.INFO, settings.sqlalchemy_level),
        "sqlalchemy.pool": settings.sqlalchemy_level,
        "pydantic_ai": settings.pydantic_ai_level,
    }
    stdlib = LoggingConfig(
        root={"level": settings.level, "handlers": ["console"]},
        formatters={
            "standard": {
                "()": "structlog.stdlib.ProcessorFormatter",
                "processors": stdlib_processors,
            },
        },
        handlers={
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
                "stream": "ext://sys.stderr",
            },
        },
        loggers={name: {"level": level, "propagate": True} for name, level in levels.items()},
    )
    # Route framework logs directly to stderr so repeat app construction starts no queue thread.
    stdlib.loggers["litestar"]["handlers"] = ["console"]
    stdlib.handlers.pop("queue_listener", None)

    return StructLoggingConfig(
        processors=processors,
        logger_factory=structlog.WriteLoggerFactory(file=sys.stderr),
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelNamesMapping()[settings.level]),
        standard_lib_logging_config=stdlib,
    )
