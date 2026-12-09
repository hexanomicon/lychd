"""Verify the Nexus Paths and Execution endpoints, including sharing paths from the page."""

from collections.abc import AsyncGenerator, Callable
from contextlib import asynccontextmanager
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from httpx2 import ASGITransport, AsyncClient
from litestar import Litestar
from litestar.di import Provide

from lychd.api.dev import SandboxPlaygroundController
from lychd.api.nexus import NexusController
from lychd.config import settings
from lychd.config.commands import COMMAND_CATALOG
from lychd.config.settings import ExecutionSettings
from lychd.domain.sandbox.service import Sandbox
from tests.conftest import SandboxLayout


@asynccontextmanager
async def _client(provide: Callable[[], Sandbox], config_file: Path | None = None) -> AsyncGenerator[AsyncClient]:
    """Open a client to an app with the Nexus and Try it routes and the given dependencies.

    Args:
        provide: Builds the sandbox for each request.
        config_file: The settings file grants are written to.

    Yields:
        A client addressed to 127.0.0.1, as the browser would be.
    """
    application = Litestar(
        route_handlers=[NexusController, SandboxPlaygroundController],
        dependencies={
            "sandbox": Provide(provide, sync_to_thread=False),
            "config_file": Provide(lambda: config_file, sync_to_thread=False),
        },
    )
    transport = ASGITransport(app=application)  # pyright: ignore[reportArgumentType]
    async with AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
        yield client


async def _get(sandbox: Sandbox, url: str) -> Any:
    """Call one endpoint with a fixed sandbox.

    Args:
        sandbox: The sandbox the controller receives.
        url: The endpoint to call.

    Returns:
        The decoded JSON body of a 200 response.
    """
    async with _client(lambda: sandbox) as client:
        response = await client.get(url)
    assert response.status_code == 200
    return response.json()


@pytest.fixture
def config_file(sandbox_layout: SandboxLayout, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Use a temporary lychd.toml, with no environment overrides for the shared folders.

    Args:
        sandbox_layout: The temporary folders.
        monkeypatch: Fixture for pointing the settings loader at the file.

    Returns:
        The settings file inside the temporary Codex folder.
    """
    path = sandbox_layout.paths.config / "lychd.toml"
    monkeypatch.setattr(settings, "get_config_path", lambda: path)
    for variable in ("LYCHD__LIBRARY_SOURCES", "LYCHD__WORK_SOURCES"):
        monkeypatch.delenv(variable, raising=False)
    return path


@pytest.mark.integration
@pytest.mark.asyncio
async def test_paths_lists_read_only_and_read_write_folders(sandbox_layout: SandboxLayout) -> None:
    """Return each shared folder with its source, the closed Crypt folders and read-only settings."""
    body = await _get(sandbox_layout.sandbox, "/api/nexus/paths")

    assert [(item["source"], item["resolved"]) for item in body["read_write"]] == [
        ("crypt", str(sandbox_layout.crypt)),
        ("work_sources", str(sandbox_layout.work)),
    ]
    assert [item["source"] for item in body["read_only"]] == ["codex", "cache", "models", "library_sources"]
    assert all(item["exists"] and item["kind"] == "folder" for item in body["read_only"])
    assert [item["removable"] for item in body["read_only"]] == [False, False, False, True]
    assert body["protected"] == [str(sandbox_layout.crypt / "postgres"), str(sandbox_layout.crypt / "extensions")]
    codex = sandbox_layout.paths.config
    assert body["write_protected"] == [str(codex / "lychd.toml"), str(codex / "runes")]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_execution_lists_the_whole_catalog(sandbox_layout: SandboxLayout) -> None:
    """Return every catalog command, with only the configured ones switched on."""
    sandbox = replace(sandbox_layout.sandbox, execution=ExecutionSettings(allowed_commands=["ls", "cat"]))
    body = await _get(sandbox, "/api/nexus/execution")

    assert body["mode"] == "native"
    assert body["sandbox"]["backend"] == "none"
    assert [command["name"] for command in body["commands"]] == list(COMMAND_CATALOG)
    assert {command["name"] for command in body["commands"] if command["enabled"]} == {"ls", "cat"}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_share_read_then_unshare(sandbox_layout: SandboxLayout, config_file: Path) -> None:
    """Allow a folder on the Paths page, read a file in it on Try it, remove it, and be refused."""
    outside, secret = sandbox_layout.outside, str(sandbox_layout.outside / "secret.txt")

    async with _client(
        lambda: Sandbox.from_settings(settings.get_settings(), sandbox_layout.paths), config_file
    ) as client:
        before = await client.post("/api/dev/sandbox/read", json={"path": secret})
        shared = await client.post("/api/nexus/paths", json={"path": str(outside), "mode": "ro"})
        listed = (await client.get("/api/nexus/paths")).json()
        read = await client.post("/api/dev/sandbox/read", json={"path": secret})
        removed = await client.delete("/api/nexus/paths", params={"path": str(outside)})
        after = await client.post("/api/dev/sandbox/read", json={"path": secret})

    assert before.status_code == 403
    assert shared.status_code == 201
    assert shared.json()["mode"] == "ro"
    assert str(outside) in [item["resolved"] for item in listed["read_only"] if item["removable"]]
    assert (read.status_code, read.json()["stdout"]) == (201, "secret\n")
    assert removed.status_code == 204
    assert after.status_code == 403


@pytest.mark.integration
@pytest.mark.asyncio
async def test_refusals_carry_a_message(sandbox_layout: SandboxLayout, config_file: Path) -> None:
    """Answer a missing path with 400 and an unknown removal with 404, each with a message."""
    async with _client(lambda: sandbox_layout.sandbox, config_file) as client:
        missing = await client.post("/api/nexus/paths", json={"path": str(sandbox_layout.outside / "nope")})
        unknown = await client.delete("/api/nexus/paths", params={"path": str(sandbox_layout.crypt)})

    assert (missing.status_code, "nothing exists" in missing.json()["message"]) == (400, True)
    assert (unknown.status_code, "cannot be removed" in unknown.json()["message"]) == (404, True)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_environment_override_is_a_conflict(
    sandbox_layout: SandboxLayout, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Answer 409 when an environment variable would hide the edit."""
    monkeypatch.setenv("LYCHD__WORK_SOURCES", "[]")
    async with _client(lambda: sandbox_layout.sandbox, config_file) as client:
        response = await client.post("/api/nexus/paths", json={"path": str(sandbox_layout.outside), "mode": "rw"})
    assert response.status_code == 409


@pytest.mark.integration
@pytest.mark.asyncio
async def test_browse_lists_a_folder(sandbox_layout: SandboxLayout) -> None:
    """List a folder's items for the picker, and answer 404 for a missing one."""
    async with _client(lambda: sandbox_layout.sandbox) as client:
        listing = await client.get("/api/nexus/browse", params={"path": str(sandbox_layout.library)})
        missing = await client.get("/api/nexus/browse", params={"path": str(sandbox_layout.library / "nope")})

    assert listing.status_code == 200
    assert [(entry["name"], entry["kind"]) for entry in listing.json()["entries"]] == [("notes.txt", "file")]
    assert listing.json()["parent"] == str(sandbox_layout.library.parent)
    assert missing.status_code == 404


@pytest.mark.integration
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("method", "url"),
    [("GET", "/api/nexus/paths"), ("POST", "/api/nexus/paths"), ("POST", "/api/dev/sandbox/run")],
)
async def test_requests_for_other_hosts_are_refused(sandbox_layout: SandboxLayout, method: str, url: str) -> None:
    """Refuse requests whose Host header names another site, as after DNS rebinding."""
    async with _client(lambda: sandbox_layout.sandbox) as client:
        response = await client.request(
            method, url, json={"path": "~", "command": "ls"}, headers={"host": "evil.example:7134"}
        )
    assert response.status_code == 403
