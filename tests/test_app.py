"""Verify HTTP liveness through the configured ASGI application."""

import pytest
from httpx2 import ASGITransport, AsyncClient

from lychd import app
from lychd.config.settings import Settings


@pytest.mark.integration
@pytest.mark.asyncio
async def test_health_route(monkeypatch: pytest.MonkeyPatch) -> None:
    """Return HTTP 200 and `{"status": "ok"}` for `GET /health`.

    Start and stop the app using default settings. Send the request in process
    so the test needs neither a listening port nor PostgreSQL.

    Args:
        monkeypatch: Fixture for isolating the app from user settings.
    """
    settings = Settings.model_construct()
    monkeypatch.setattr(app, "get_settings", lambda: settings)

    application = app.create_app()
    # Litestar and HTTPX2 use different type definitions for the ASGI protocol.
    transport = ASGITransport(app=application)  # pyright: ignore[reportArgumentType]
    async with application.lifespan(), AsyncClient(transport=transport, base_url="http://testserver") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
