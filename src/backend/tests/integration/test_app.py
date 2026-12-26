"""Verify ASGI startup, plugin registration, and HTTP liveness."""

from functools import partial
from http import HTTPStatus
from pathlib import Path
from unittest.mock import Mock

import pytest
from advanced_alchemy.exceptions import DuplicateKeyError, IntegrityError, NotFoundError, RepositoryError
from advanced_alchemy.extensions.litestar import SQLAlchemyPlugin
from httpx2 import ASGITransport, AsyncClient, Response
from litestar import Response as LitestarResponse
from litestar import get
from litestar.exceptions import HTTPException, ValidationException
from litestar.plugins.problem_details import ProblemDetailsException
from litestar_queues import QueuePlugin
from litestar_queues.backends.advanced_alchemy import SQLAlchemyBackendConfig
from pydantic import SecretStr
from structlog.testing import capture_logs

from lychd import app
from lychd.config import db, settings
from lychd.config.server import ServerSettings
from lychd.server.startup import verify_database_on_startup


@pytest.fixture
def server_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ServerSettings:
    """Supply in-memory settings and preserve the test runner's logging configuration.

    Args:
        monkeypatch (pytest.MonkeyPatch): Isolates settings loading and process-wide logger setup.
        tmp_path (Path): Holds a password file for tests that enable PostgreSQL, in place of /run/secrets.

    Returns:
        ServerSettings: Settings the app factory will read for this test.
    """
    (tmp_path / "lychd_db_password").write_text("test password", encoding="utf-8")
    monkeypatch.setattr(db, "build_database_config", partial(db.build_database_config, secrets_dir=tmp_path))
    configured = settings.Settings.model_construct()
    monkeypatch.setattr(settings, "get_settings", lambda: configured)
    monkeypatch.setattr("logging.config.dictConfig", Mock())
    monkeypatch.setattr("structlog.configure", Mock())
    return configured.server


@pytest.mark.integration
def test_memory_profile_skips_database_and_queue(server_settings: ServerSettings) -> None:
    """Keep the memory profile usable without a PostgreSQL service.

    Args:
        server_settings (ServerSettings): Settings read by the application factory.
    """
    server_settings.database.profile = "memory"

    assert not any(isinstance(plugin, (SQLAlchemyPlugin, QueuePlugin)) for plugin in app.create_app().plugins)


@pytest.mark.integration
def test_startup_checks_the_schema_only_when_postgres_is_enabled(server_settings: ServerSettings) -> None:
    """Register the schema check with PostgreSQL and skip it for the memory profile.

    Args:
        server_settings (ServerSettings): Settings read by the application factory.
    """
    server_settings.database.profile = "memory"
    assert verify_database_on_startup not in app.create_app().on_startup

    server_settings.database.profile = "postgres"
    assert verify_database_on_startup in app.create_app().on_startup


@pytest.mark.integration
def test_postgres_queue_shares_database_with_external_worker(server_settings: ServerSettings) -> None:
    """Use the web database and apply the configured concurrency to the dedicated worker.

    Args:
        server_settings (ServerSettings): Settings read by the application factory.
    """
    server_settings.database.profile = "postgres"
    server_settings.jobs.max_concurrency = 3

    plugins = app.create_app().plugins
    queue = plugins.get(QueuePlugin).config
    assert isinstance(queue.queue_backend, SQLAlchemyBackendConfig)
    assert queue.queue_backend.sqlalchemy_config is plugins.get(SQLAlchemyPlugin).config[0]
    assert queue.worker.placement == "external"
    assert queue.worker.max_concurrency == 3


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.usefixtures("server_settings")
async def test_health_route() -> None:
    """Run the app lifespan and check the response to GET /health."""
    application = app.create_app()
    # Litestar and HTTPX2 use different type definitions for the ASGI protocol.
    transport = ASGITransport(app=application)  # pyright: ignore[reportArgumentType]
    async with application.lifespan(), AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize("verbose", [False, True], ids=["default", "headers-and-cookies"])
async def test_http_logs_mask_tokens(server_settings: ServerSettings, *, verbose: bool) -> None:
    """Keep CSRF and authentication tokens out of both HTTP log events.

    Args:
        server_settings (ServerSettings): Application settings with a custom CSRF cookie name.
        verbose (bool): Include raw headers and parsed cookies in both events.
    """
    server_settings.web.csrf_cookie_name = "LychD-CSRF"
    if verbose:
        server_settings.logging.request_fields = ["headers", "cookies"]
        server_settings.logging.response_fields = ["headers", "cookies"]

    @get("/log-test")
    async def send_tokens() -> LitestarResponse[str]:
        """Return a known token in both response fields to exercise the log middleware.

        Returns:
            LitestarResponse[str]: Response with a CSRF header and cookie.
        """
        response = LitestarResponse("ok", headers={"X-CsrfToken": "secret-response-header"})
        response.set_cookie(server_settings.web.csrf_cookie_name, "secret-response-cookie")
        return response

    application = app.create_app()
    application.register(send_tokens)
    transport = ASGITransport(app=application)  # pyright: ignore[reportArgumentType]
    headers = {
        "X-CsrfToken": "secret-request-header",
        "Cookie": "LychD-CSRF=secret-request-cookie; session=secret-session",
        "Authorization": "Bearer secret-bearer",
    }
    with capture_logs() as logs:
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            response = await client.get("/log-test", headers=headers)

    assert response.status_code == 200
    assert response.cookies["LychD-CSRF"] == "secret-response-cookie"
    request_log, response_log = (entry for entry in logs if entry["event"] in {"HTTP Request", "HTTP Response"})
    assert "secret-" not in str([request_log, response_log])
    if verbose:
        assert request_log["headers"]["cookie"] == "*****"
        assert request_log["headers"]["authorization"] == "*****"
        assert request_log["cookies"] == {"LychD-CSRF": "*****", "session": "*****"}
        assert response_log["cookies"]["LychD-CSRF"] == "*****"
    else:
        assert "headers" not in request_log
        assert "headers" not in response_log


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize("log_body", [False, True], ids=["default", "response-body"])
async def test_file_preview_is_private_in_http_logs(
    server_settings: ServerSettings, tmp_path: Path, *, log_body: bool
) -> None:
    """Keep operator content out of HTTP logs while preserving ordinary route logging.

    Args:
        server_settings (ServerSettings): Holds the preview credential and HTTP log configuration.
        tmp_path (Path): Temporary directory granted to the operator.
        log_body (bool): Enable response body logging for the application.
    """
    file = tmp_path / "note.txt"
    file.write_text("private preview content", encoding="utf-8")
    settings.get_settings().lychd.library_sources = [tmp_path]
    server_settings.web.nexus_read_token = SecretStr("preview-credential")
    if log_body:
        server_settings.logging.response_fields = ["body", "status_code"]
    transport = ASGITransport(app=app.create_app())  # pyright: ignore[reportArgumentType]
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        with capture_logs() as logs:
            response = await client.get(
                "/nexus/files", params={"path": str(file)}, headers={"Authorization": "Bearer preview-credential"}
            )
            await client.get("/health")
    assert response.json() == {"text": "private preview content"}
    assert "private preview content" not in str(logs)
    assert "preview-credential" not in str(logs)
    requests = [entry["path"] for entry in logs if entry["event"] == "HTTP Request"]
    assert requests == (["/health"] if log_body else ["/nexus/files", "/health"])
    responses = [entry for entry in logs if entry["event"] == "HTTP Response"]
    assert len(responses) == len(requests)
    assert ("body" in responses[-1]) == log_body


async def _request_error(error: Exception) -> Response:
    """Request a test-only route that raises the supplied exception.

    Args:
        error (Exception): Failure to pass through the application's exception handlers.

    Returns:
        Response: HTTP response returned by the configured application.
    """

    @get("/problem")
    async def raise_error() -> None:
        """Raise the exception under test."""
        raise error

    application = app.create_app()
    application.register(raise_error)
    transport = ASGITransport(app=application)  # pyright: ignore[reportArgumentType]
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.get("/problem")


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.usefixtures("server_settings")
@pytest.mark.parametrize(
    ("error", "expected"),
    [
        pytest.param(
            ValidationException(
                detail="Invalid page size",
                headers={"Content-Language": "en"},
                extra=[{"key": "size", "message": "Must be positive"}],
            ),
            {
                "status": 400,
                "title": "Bad Request",
                "detail": "Invalid page size",
                "extra": [{"key": "size", "message": "Must be positive"}],
            },
            id="validation-details",
        ),
        pytest.param(
            HTTPException(status_code=500, detail="Unable to connect to internal service", extra={"node": "internal"}),
            {"status": 500, "title": "Internal Server Error", "detail": "Internal Server Error"},
            id="private-server-error",
        ),
        pytest.param(
            HTTPException(status_code=499, detail="Request cancelled by caller"),
            {"status": 499, "title": "HTTP error", "detail": "Request cancelled by caller"},
            id="nonstandard-status",
        ),
        pytest.param(
            ProblemDetailsException(
                status_code=409,
                title="Version conflict",
                detail="Refresh before retrying",
                type_="/problems/version-conflict",
                instance="/revisions/42",
            ),
            {
                "status": 409,
                "title": "Version conflict",
                "detail": "Refresh before retrying",
                "type": "/problems/version-conflict",
                "instance": "/revisions/42",
            },
            id="prebuilt-client-problem",
        ),
        pytest.param(
            ProblemDetailsException(
                status_code=500, title="Private diagnostic", detail="Private failure", extra={"node": "internal"}
            ),
            {"status": 500, "title": "Internal Server Error", "detail": "Internal Server Error"},
            id="prebuilt-server-problem",
        ),
    ],
)
async def test_http_exception_response(error: HTTPException, expected: dict[str, object]) -> None:
    """Verify the application's Problem Details conversion through an HTTP request.

    Args:
        error (HTTPException): Exception raised by the test route.
        expected (dict[str, object]): Public problem details for this exception.
    """
    response = await _request_error(error)

    assert response.status_code == error.status_code
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == expected
    for name, value in (error.headers or {}).items():
        assert response.headers[name] == value


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("error", "status"),
    [
        pytest.param(ValueError("unhandled failure"), HTTPStatus.INTERNAL_SERVER_ERROR, id="unexpected"),
        pytest.param(NotFoundError("missing private record"), HTTPStatus.NOT_FOUND, id="missing-record"),
        pytest.param(DuplicateKeyError("private key already exists"), HTTPStatus.CONFLICT, id="duplicate-key"),
        pytest.param(IntegrityError("private constraint failed"), HTTPStatus.CONFLICT, id="integrity"),
        pytest.param(RepositoryError("private database failure"), HTTPStatus.INTERNAL_SERVER_ERROR, id="repository"),
        pytest.param(HTTPException(status_code=409), HTTPStatus.CONFLICT, id="explicit-http-conflict"),
    ],
)
async def test_failure_response_and_error_log(
    error: Exception, status: HTTPStatus, server_settings: ServerSettings
) -> None:
    """Check public problem details and error-log counts for server and client failures.

    Args:
        error (Exception): Failure raised by the test route.
        status (HTTPStatus): Expected response status and public reason phrase.
        server_settings (ServerSettings): Holds the database profile used at app construction.
    """
    if isinstance(error, RepositoryError):
        server_settings.database.profile = "postgres"

    with capture_logs() as logs:
        response = await _request_error(error)

    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {"status": status, "title": status.phrase, "detail": status.phrase}
    errors = [entry for entry in logs if entry["log_level"] == "error"]
    assert len(errors) == (1 if status == HTTPStatus.INTERNAL_SERVER_ERROR else 0)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_unexpected_error_debug_response(server_settings: ServerSettings) -> None:
    """Check that the debug profile serves Litestar's traceback for unexpected failures.

    Args:
        server_settings (ServerSettings): Enables debug mode for the test application.
    """
    server_settings.web.debug = True
    response = await _request_error(ValueError("unexpected failure in test route"))

    assert response.status_code == HTTPStatus.INTERNAL_SERVER_ERROR
    assert response.headers["content-type"].startswith("text/plain")
    assert "Traceback" in response.text
    assert "ValueError: unexpected failure in test route" in response.text
