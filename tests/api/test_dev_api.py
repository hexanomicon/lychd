"""Verify the development-only Nexus test page and sandbox endpoints."""

from typing import Any

import httpx2
import pytest
from httpx2 import ASGITransport, AsyncClient
from litestar import Litestar
from litestar.di import Provide

from lychd import app
from lychd.api.dev import SandboxPlaygroundController
from lychd.config.server import ServerSettings, WebSettings
from lychd.config.settings import Settings
from tests.conftest import SandboxLayout


async def _full_app_request(monkeypatch: pytest.MonkeyPatch, *, debug: bool, method: str, url: str) -> httpx2.Response:
    """Send one request to the real application, built with debug on or off.

    Args:
        monkeypatch: Fixture for isolating the app from user settings.
        debug: The `server.web.debug` setting.
        method: The HTTP method.
        url: The path to request.

    Returns:
        The response.
    """
    server = ServerSettings(web=WebSettings(debug=debug))
    monkeypatch.setattr(app, "get_settings", lambda: Settings.model_construct(server=server))
    application = app.create_app()
    transport = ASGITransport(app=application)  # pyright: ignore[reportArgumentType]
    async with application.lifespan(), AsyncClient(transport=transport, base_url="http://testserver") as client:
        return await client.request(method, url, json={"command": "ls"})


async def _post(layout: SandboxLayout, url: str, body: dict[str, Any]) -> httpx2.Response:
    """Post to a playground endpoint on an app that injects the layout's sandbox.

    Args:
        layout: The temporary folders and their sandbox.
        url: The endpoint to call.
        body: The JSON request body.

    Returns:
        The response.
    """
    application = Litestar(
        route_handlers=[SandboxPlaygroundController],
        dependencies={"sandbox": Provide(lambda: layout.sandbox, sync_to_thread=False)},
    )
    transport = ASGITransport(app=application)  # pyright: ignore[reportArgumentType]
    async with AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
        return await client.post(url, json=body)


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize(("method", "url"), [("GET", "/dev/nexus"), ("POST", "/api/dev/sandbox/run")])
async def test_dev_routes_are_absent_without_debug(monkeypatch: pytest.MonkeyPatch, method: str, url: str) -> None:
    """Serve no test page and no command endpoint unless debug is on."""
    response = await _full_app_request(monkeypatch, debug=False, method=method, url=url)
    assert response.status_code == 404


@pytest.mark.integration
@pytest.mark.asyncio
async def test_dev_page_is_served_in_debug(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the HTML test page in debug mode."""
    response = await _full_app_request(monkeypatch, debug=True, method="GET", url="/dev/nexus")
    assert response.status_code == 200
    assert "Nexus test page" in response.text


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("command", "status", "outcome"),
    [
        ("mkdir -p notes/today", 201, "ran"),
        ("cat /etc/passwd", 403, "denied"),
        ("rm -rf .", 403, "denied"),
        ("sort -o /tmp/out notes", 403, "denied"),
        ("cat 'unclosed", 400, "error"),
    ],
)
async def test_run_goes_through_the_guard(
    sandbox_layout: SandboxLayout, command: str, status: int, outcome: str
) -> None:
    """Run allowed commands; answer refusals with 403 and bad input with 400, each with a result body."""
    response = await _post(sandbox_layout, "/api/dev/sandbox/run", {"command": command})
    assert (response.status_code, response.json()["outcome"]) == (status, outcome)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_write_to_read_only_folder_is_denied(sandbox_layout: SandboxLayout) -> None:
    """Refuse a write into the read-only library through the write endpoint."""
    body = {"path": str(sandbox_layout.library / "notes.txt"), "content": "x"}
    response = await _post(sandbox_layout, "/api/dev/sandbox/write", body)
    assert response.status_code == 403
    assert "read-only" in response.json()["message"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_read_returns_file_text(sandbox_layout: SandboxLayout) -> None:
    """Read a library file through the read endpoint."""
    response = await _post(sandbox_layout, "/api/dev/sandbox/read", {"path": str(sandbox_layout.library / "notes.txt")})
    assert response.json()["stdout"].startswith("alpha")
