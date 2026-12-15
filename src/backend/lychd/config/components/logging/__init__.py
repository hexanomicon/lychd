"""Configure CLI diagnostics and the Litestar HTTP and application loggers.

`settings` defines the server logging model. The standalone CLI loads only the logging setup.
"""

from __future__ import annotations

import json
import logging
import sys
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from litestar.logging.config import StructLoggingConfig
    from litestar.plugins.structlog import StructlogConfig
    from structlog.typing import Processor

    from lychd.config.components.logging.settings import LoggingSettings


def configure_cli_logging() -> None:
    """Write structlog events to stderr as terminal text or newline-delimited JSON."""
    import structlog

    processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
    ]
    # Commands own stdout. Check the log stream so piping a command result keeps terminal diagnostics readable.
    if sys.stderr.isatty():
        processors.append(structlog.dev.ConsoleRenderer(exception_formatter=structlog.dev.plain_traceback))
    else:
        processors.extend(
            (
                structlog.processors.format_exc_info,
                structlog.processors.EventRenamer("message"),
                structlog.processors.JSONRenderer(),
            )
        )
    structlog.configure(
        processors=processors,
        logger_factory=structlog.WriteLoggerFactory(file=sys.stderr),
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    )


def build_structlog_config(settings: LoggingSettings, *, csrf_cookie_name: str | None = None) -> StructlogConfig:
    """Build the HTTP logging plugin configuration.

    Args:
        settings (LoggingSettings): Log levels, format override, and request and response fields.
        csrf_cookie_name (str | None): CSRF cookie to mask. None uses Litestar's default.

    Returns:
        StructlogConfig: Plugin configuration using JSON by default when neither output stream
            is a terminal.
    """
    from litestar.config.csrf import CSRFConfig
    from litestar.middleware.logging import LoggingMiddlewareConfig
    from litestar.plugins.structlog import StructlogConfig

    is_tty = sys.stderr.isatty() or sys.stdout.isatty()
    as_json = settings.json_format if settings.json_format is not None else not is_tty
    middleware = LoggingMiddlewareConfig(
        request_log_fields=settings.request_fields,
        response_log_fields=settings.response_fields,
        # Keep ordinary request logs for file previews. Body logging would record the file itself.
        exclude_opt_key="exclude_http_body_logging" if "body" in settings.response_fields else None,
    )
    cookie_name = csrf_cookie_name or CSRFConfig.cookie_name
    middleware.request_cookies_to_obfuscate.add(cookie_name)
    middleware.response_cookies_to_obfuscate.add(cookie_name)
    # Request headers also carry the raw Cookie string, independently of parsed cookie logging.
    middleware.request_headers_to_obfuscate.update({CSRFConfig.header_name, "Cookie"})
    middleware.response_headers_to_obfuscate.add(CSRFConfig.header_name)
    return StructlogConfig(
        structlog_logging_config=_build_logging_config(settings, as_json=as_json),
        middleware_logging_config=middleware,
    )


def _build_logging_config(settings: LoggingSettings, *, as_json: bool) -> StructLoggingConfig:
    """Build the shared structlog and standard-library logging configuration.

    Args:
        settings (LoggingSettings): Root and dependency log levels.
        as_json (bool): Whether to render records as JSON instead of terminal text.

    Returns:
        StructLoggingConfig: Settings that route structlog and standard-library records to stderr.
    """
    import structlog
    from litestar.logging.config import (
        LoggingConfig,
        StructLoggingConfig,
        default_structlog_processors,
        default_structlog_standard_lib_processors,
    )

    from lychd.lib.log import log_server_error

    processors = default_structlog_processors(as_json=as_json, json_serializer=json.dumps)
    stdlib_processors = default_structlog_standard_lib_processors(as_json=as_json)
    if as_json:
        processors.insert(-1, structlog.processors.EventRenamer("message"))
        stdlib_processors[-1:-1] = [
            structlog.processors.format_exc_info,
            structlog.processors.EventRenamer("message"),
        ]
    else:
        from structlog.dev import ConsoleRenderer, RichTracebackFormatter

        renderer = ConsoleRenderer(
            colors=sys.stderr.isatty(),
            exception_formatter=RichTracebackFormatter(max_frames=1, show_locals=False, width=80),
        )
        processors[-1] = renderer
        stdlib_processors[-1] = renderer

    levels = {
        "_granian": settings.granian_level,
        "granian.access": settings.granian_level,
        "litestar_queues": settings.queues_level,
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
        log_exceptions="always",
        exception_logging_handler=log_server_error,
        processors=processors,
        logger_factory=structlog.WriteLoggerFactory(file=sys.stderr),
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelNamesMapping()[settings.level]),
        standard_lib_logging_config=stdlib,
    )
