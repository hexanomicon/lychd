"""Configure Problem Details responses and classify errors for HTTP exception logging."""

from http import HTTPStatus

from advanced_alchemy.exceptions import IntegrityError, NotFoundError
from litestar.exceptions import HTTPException
from litestar.plugins.problem_details import ProblemDetailsConfig, ProblemDetailsException


def build_problem_details_config(*, debug: bool) -> ProblemDetailsConfig:
    """Register HTTP and repository error conversions for the server.

    Args:
        debug (bool): Leave unexpected exceptions to Litestar's debugger when enabled.

    Returns:
        ProblemDetailsConfig: Plugin settings for this application instance.
    """
    handled: list[type[Exception]] = [HTTPException, ProblemDetailsException, NotFoundError, IntegrityError]
    if not debug:
        handled.append(Exception)
    return ProblemDetailsConfig(
        enable_for_all_http_exceptions=True,
        exception_to_problem_detail_map=dict.fromkeys(handled, to_problem_details),
    )


def get_error_status(error: BaseException) -> int:
    """Select the HTTP status used for the response and for exception logging.

    Args:
        error (BaseException): Exception raised while serving a request.

    Returns:
        int: Explicit HTTP status, missing record (404), integrity conflict (409), or internal error (500).
    """
    if isinstance(error, HTTPException):
        return error.status_code
    if isinstance(error, NotFoundError):
        return HTTPStatus.NOT_FOUND
    if isinstance(error, IntegrityError):
        return HTTPStatus.CONFLICT
    return HTTPStatus.INTERNAL_SERVER_ERROR


def to_problem_details(error: Exception) -> ProblemDetailsException:
    """Format an exception for the HTTP client, preserving public HTTP details and headers.

    Repository errors and internal failures expose only the status phrase. Extension
    status codes without a standard phrase use a generic title.

    Args:
        error (Exception): Exception caught while handling an HTTP request.

    Returns:
        ProblemDetailsException: Problem carrying the HTTP status, headers, and public error details.
    """
    status = get_error_status(error)
    if isinstance(error, ProblemDetailsException) and status != HTTPStatus.INTERNAL_SERVER_ERROR:
        return error
    try:
        title = HTTPStatus(status).phrase
    except ValueError:
        title = "HTTP error"
    if isinstance(error, HTTPException) and status != HTTPStatus.INTERNAL_SERVER_ERROR:
        return ProblemDetailsException(
            status_code=status, title=title, detail=error.detail, extra=error.extra, headers=error.headers
        )
    return ProblemDetailsException(
        status_code=status,
        title=title,
        detail=title,
        headers=error.headers if isinstance(error, HTTPException) else None,
    )
