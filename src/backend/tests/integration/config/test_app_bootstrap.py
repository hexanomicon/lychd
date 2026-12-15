"""Exercise Vessel's HTTP middleware with operator settings loaded from TOML."""

import json
from http import HTTPStatus
from pathlib import Path
from unittest.mock import Mock

import pytest
from httpx2 import ASGITransport, AsyncClient
from litestar import Litestar, post

from lychd.app import create_app


@pytest.fixture
def web_app(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> Litestar:
    """Load a real TOML configuration and add a route that exercises CSRF.

    Args:
        settings_file (Path): Isolated location for the operator's settings.
        monkeypatch (pytest.MonkeyPatch): Preserves process-wide logging used by the test runner.

    Returns:
        Litestar: Vessel with operator-defined CORS and CSRF settings.
    """
    settings_file.parent.mkdir()
    secret_file = settings_file.parent.with_name("csrf-key")
    secret_file.write_text("test-csrf-key\n", encoding="utf-8")
    settings_file.write_text(
        f"""\
        [server.database]
        host = "127.0.0.1"

        [server.web]
        allowed_cors_origins = ["https://altar.example"]
        secret_key_file = {json.dumps(str(secret_file), ensure_ascii=False)}
        csrf_cookie_name = "lychd-csrf"
        csrf_cookie_secure = true
        """,
        encoding="utf-8",
    )
    monkeypatch.setattr("logging.config.dictConfig", Mock())
    monkeypatch.setattr("structlog.configure", Mock())

    @post("/test-change")
    async def change() -> None:
        """Provide an unsafe method to exercise CSRF in isolation from domain logic."""

    app = create_app(codex=settings_file.parent)
    app.register(change)
    return app


@pytest.mark.integration
def test_bootstrap_rejects_missing_csrf_key_file(settings_file: Path) -> None:
    """Fail startup when a configured signing key cannot be loaded.

    Args:
        settings_file (Path): Isolated location for the operator's settings.
    """
    settings_file.parent.mkdir()
    missing_key = settings_file.parent / "missing-key"
    settings_file.write_text(
        '[server.database]\nhost = "127.0.0.1"\n'
        f"[server.web]\nsecret_key_file = {json.dumps(str(missing_key), ensure_ascii=False)}\n",
        encoding="utf-8",
    )

    with pytest.raises(OSError, match="Credential file is missing"):
        create_app(codex=settings_file.parent)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_bootstrap_applies_web_settings(web_app: Litestar) -> None:
    """Apply CORS and enforce the configured CSRF policy through the app factory.

    Args:
        web_app (Litestar): Vessel configured from the operator's TOML file.
    """
    transport = ASGITransport(app=web_app)  # pyright: ignore[reportArgumentType]
    async with web_app.lifespan(), AsyncClient(transport=transport, base_url="https://vessel.example") as client:
        allowed = await client.get("/health", headers={"Origin": "https://altar.example"})
        other = await client.get("/health", headers={"Origin": "https://other.example"})
        denied = await client.post("/test-change")
        accepted = await client.post("/test-change", headers={"x-csrftoken": client.cookies["lychd-csrf"]})

    assert allowed.status_code == HTTPStatus.OK
    assert allowed.headers["access-control-allow-origin"] == "https://altar.example"
    assert "access-control-allow-origin" not in other.headers
    assert "; secure" in allowed.headers["set-cookie"].lower()
    assert denied.status_code == HTTPStatus.FORBIDDEN
    assert accepted.status_code == HTTPStatus.CREATED
