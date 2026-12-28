"""Verify the Nexus read grant, OS file boundary, and error responses through Vessel's HTTP API."""

import json
import os
from pathlib import Path

import pytest
from httpx2 import ASGITransport, AsyncClient
from litestar.routes import HTTPRoute

from lychd.app import create_app
from lychd.config import settings
from lychd.system.file_preview import PREVIEW_LIMIT


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Configure private test roots and an operator credential for the normal app factory.

    Args:
        tmp_path (Path): Temporary parent directory containing the test workspace.
        monkeypatch (pytest.MonkeyPatch): Isolates server settings from the user's configuration.

    Returns:
        Path: Directory assigned as the read-only library root.
    """
    root = tmp_path / "library"
    root.mkdir()
    monkeypatch.setattr(settings, "get_config_path", lambda: tmp_path / "lychd.toml")
    monkeypatch.setenv("SERVER__DATABASE__PROFILE", "memory")
    monkeypatch.setenv("SERVER__WEB__NEXUS_READ_TOKEN", "test-operator")
    monkeypatch.setenv("LYCHD__LIBRARY_SOURCES", json.dumps([str(root)]))
    monkeypatch.setenv("LYCHD__WORK_SOURCES", "[]")
    return root


def _client() -> AsyncClient:
    """Create the HTTP client for the application loaded from this test's settings.

    Returns:
        AsyncClient: In-process HTTP client carrying the test operator's bearer credential.
    """
    transport = ASGITransport(app=create_app())  # pyright: ignore[reportArgumentType]
    return AsyncClient(
        transport=transport,
        base_url="http://testserver",
        headers={"Authorization": "Bearer test-operator"},
    )


@pytest.mark.integration
@pytest.mark.usefixtures("workspace")
def test_http_routes_declare_access() -> None:
    """Keep the public health endpoint explicit and require a documented guard on other application handlers."""
    for route in create_app().routes:
        if not isinstance(route, HTTPRoute):
            continue
        for handler in route.route_handlers:
            if not handler.fn.__module__.startswith("lychd."):
                continue
            if route.path in {"/health", "/health/ready"} and handler.http_methods == {"GET"}:
                assert handler.security == []
            else:
                assert handler.security, route.path
                assert handler.resolve_guards(), route.path  # pyright: ignore[reportUnknownMemberType]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_file_preview_grants(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Read both kinds of granted root and reject files or credentials outside the grant.

    Args:
        workspace (Path): Approved library root.
        monkeypatch (pytest.MonkeyPatch): Configures the separate read-write root.
    """
    work = workspace.with_name("work")
    work.mkdir()
    monkeypatch.setenv("LYCHD__WORK_SOURCES", json.dumps([str(work)]))
    for root in (workspace, work):
        (root / "note").write_bytes("Čítaj\r\n".encode())
    outside = workspace.with_name("private")
    outside.write_bytes(b"private")

    async with _client() as client:
        for root in (workspace, work):
            response = await client.get("/nexus/files", params={"path": str(root / "note")})
            assert response.status_code == 200
            assert response.json() == {"text": "Čítaj\r\n"}
            assert response.headers["cache-control"] == "no-store"
        for path in (outside, workspace / ".." / "private", workspace):
            denied = await client.get("/nexus/files", params={"path": str(path)})
            assert denied.status_code == 403
            assert denied.headers["content-type"] == "application/problem+json"
        for authorization in ("", "Bearer invalid"):
            unauthenticated = await client.get(
                "/nexus/files", headers={"Authorization": authorization}, params={"path": str(workspace / "note")}
            )
            assert unauthenticated.status_code == 401
            assert unauthenticated.headers["www-authenticate"] == "Bearer"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_preview_requires_configured_grants(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the endpoint closed when either the roots or the operator token are missing.

    Args:
        workspace (Path): Granted directory containing the sample file.
        monkeypatch (pytest.MonkeyPatch): Clears each grant before creating a new application.
    """
    path = workspace / "note"
    path.write_text("hello", encoding="utf-8")
    monkeypatch.setenv("LYCHD__LIBRARY_SOURCES", "[]")
    async with _client() as client:
        assert (await client.get("/nexus/files", params={"path": str(path)})).status_code == 403
    monkeypatch.setenv("LYCHD__LIBRARY_SOURCES", json.dumps([str(workspace)]))
    monkeypatch.delenv("SERVER__WEB__NEXUS_READ_TOKEN")
    async with _client() as client:
        assert (await client.get("/nexus/files", params={"path": str(path)})).status_code == 401


@pytest.mark.integration
@pytest.mark.asyncio
async def test_preview_response_limits(workspace: Path) -> None:
    """Distinguish missing, oversized and binary files and allow a file at the byte limit.

    Args:
        workspace (Path): Writable test directory granted for API reads.
    """
    path = workspace / "preview"
    async with _client() as client:
        for contents, status in ((None, 404), (b"\xff", 415), (b"x" * (PREVIEW_LIMIT + 1), 413)):
            if contents is not None:
                path.write_bytes(contents)
            response = await client.get("/nexus/files", params={"path": str(path)})
            assert response.status_code == status
            assert response.json()["status"] == status
            assert response.headers["content-type"] == "application/problem+json"
        path.write_bytes(b"x" * PREVIEW_LIMIT)
        assert (await client.get("/nexus/files", params={"path": str(path)})).json() == {"text": "x" * PREVIEW_LIMIT}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_preview_checks_link_destination(workspace: Path) -> None:
    """Reject a link whose target is outside the configured root.

    Args:
        workspace (Path): Approved directory containing the link.
    """
    target = workspace.with_name("private")
    target.write_bytes(b"private")
    link = workspace / "link"
    try:
        link.symlink_to(target)
    except OSError as exc:
        if os.name == "nt" and exc.winerror == 1314:
            pytest.skip("This Windows account cannot create symlinks.")
        raise
    async with _client() as client:
        assert (await client.get("/nexus/files", params={"path": str(link)})).status_code == 403
