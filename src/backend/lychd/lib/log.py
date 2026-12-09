"""Use log_server_error to record exceptions from Litestar connections."""

from __future__ import annotations

import sys
from http import HTTPStatus
from typing import TYPE_CHECKING

from lychd.lib.exceptions import get_error_status

if TYPE_CHECKING:
    from litestar.types import Logger, Scope


def log_server_error(logger: Logger, scope: Scope, _stack_trace: list[str]) -> None:
    """Log the active exception with its traceback and omit expected HTTP client errors.

    Args:
        logger (Logger): The application's structlog logger.
        scope (Scope): The HTTP or WebSocket connection that raised the exception.
        _stack_trace (list[str]): Traceback preformatted by Litestar. The logger renders the active exception.
    """
    error = sys.exception()
    if (
        scope["type"] == "http"
        and error is not None
        and HTTPStatus.BAD_REQUEST <= get_error_status(error) < HTTPStatus.INTERNAL_SERVER_ERROR
    ):
        return
    logger.error("Uncaught exception", connection_type=scope["type"], path=scope["path"], exc_info=error)
