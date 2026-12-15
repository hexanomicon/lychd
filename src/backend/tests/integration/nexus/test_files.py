"""Verify the Nexus read grant, OS file boundary, and error responses through Vessel's HTTP API."""

import json
import os
from pathlib import Path

import pytest
from httpx2 import ASGITransport, AsyncClient
from litestar.routes import HTTPRoute

from lychd.app import create_app
from lychd.system.file_preview import PREVIEW_LIMIT


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """Configure private test roots and an operator credential for the normal app factory.

    Args:
        tmp_path (Path): Temporary parent directory containing the test workspace.

    Returns:
        Path: Directory assigned as the read-only library root.
    """
    root = tmp_path / "library"
    root.mkdir()
    (tmp_path / "nexus-token").write_text("test-operator\n", encoding="utf-8")
    _write_config(root)
    return root


def _write_config(
    workspace: Path, *, library_enabled: bool = True, work_dir: Path | None = None, token_enabled: bool = True
) -> None:
    """Write the settings for the grants exercised by a test.

    Args:
        workspace (Path): Candidate read-only library root under the test Codex.
        library_enabled (bool): Whether the operator granted the read-only library root.
        work_dir (Path | None): The granted read-write root, when set.
        token_enabled (bool): Whether to configure the provisioned read token.
    """
    token_file = workspace.parent / "nexus-token"
    library = [str(workspace)] if library_enabled else []
    work = [str(work_dir)] if work_dir is not None else []
    document = (
        '[server.database]\nhost = "127.0.0.1"\n'
        f"[lychd]\nlibrary_sources = {json.dumps(library, ensure_ascii=False)}\n"
        f"work_sources = {json.dumps(work, ensure_ascii=False)}\n"
    )
    if token_enabled:
        document += f"[server.web]\nnexus_read_token_file = {json.dumps(str(token_file), ensure_ascii=False)}\n"
    (workspace.parent / "lychd.toml").write_text(document, encoding="utf-8")


def _client(workspace: Path) -> AsyncClient:
    """Create the HTTP client for the application loaded from this test's settings.

    Args:
        workspace (Path): Library root under the test Codex.

    Returns:
        AsyncClient: In-process HTTP client carrying the test operator's bearer credential.
    """
    transport = ASGITransport(app=create_app(codex=workspace.parent))  # pyright: ignore[reportArgumentType]
    return AsyncClient(
        transport=transport,
        base_url="http://testserver",
        headers={"Authorization": "Bearer test-operator"},
    )


@pytest.mark.integration
def test_http_routes_declare_access(workspace: Path) -> None:
    """Keep the public health endpoint explicit and require guards on other application handlers.

    Args:
        workspace (Path): Library root under the test Codex.
    """
    for route in create_app(codex=workspace.parent).routes:
        if not isinstance(route, HTTPRoute):
            continue
        for handler in route.route_handlers:
            if not handler.fn.__module__.startswith("lychd."):
                continue
            if route.path == "/health" and handler.http_methods == {"GET"}:
                assert handler.security == []
            else:
                assert handler.security, route.path
                assert handler.resolve_guards(), route.path  # pyright: ignore[reportUnknownMemberType]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_file_preview_grants(workspace: Path) -> None:
    """Read both kinds of granted root and reject files or credentials outside the grant.

    Args:
        workspace (Path): Approved library root.
    """
    work = workspace.with_name("work")
    work.mkdir()
    _write_config(workspace, work_dir=work)
    for root in (workspace, work):
        (root / "note").write_bytes("Čítaj\r\n".encode())
    outside = workspace.with_name("private")
    outside.write_bytes(b"private")

    async with _client(workspace) as client:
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
async def test_preview_requires_configured_grants(workspace: Path) -> None:
    """Keep the endpoint closed when either the roots or the operator token are missing.

    Args:
        workspace (Path): Granted directory containing the sample file.
    """
    path = workspace / "note"
    path.write_text("hello", encoding="utf-8")
    _write_config(workspace, library_enabled=False)
    async with _client(workspace) as client:
        assert (await client.get("/nexus/files", params={"path": str(path)})).status_code == 403
    _write_config(workspace, token_enabled=False)
    async with _client(workspace) as client:
        assert (await client.get("/nexus/files", params={"path": str(path)})).status_code == 401


@pytest.mark.integration
@pytest.mark.asyncio
async def test_preview_response_limits(workspace: Path) -> None:
    """Distinguish missing, oversized and binary files and allow a file at the byte limit.

    Args:
        workspace (Path): Writable test directory granted for API reads.
    """
    path = workspace / "preview"
    async with _client(workspace) as client:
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
    async with _client(workspace) as client:
        assert (await client.get("/nexus/files", params={"path": str(link)})).status_code == 403
