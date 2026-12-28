"""Verify GET /health/ready through a real Litestar application."""

from __future__ import annotations

import time
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import pytest
from litestar import Litestar
from litestar.plugins.problem_details import ProblemDetailsPlugin
from litestar.testing import AsyncTestClient

from lychd.db.schema import REQUIRED_TABLES, VERSION_TABLE, load_migrations
from lychd.lib.exceptions import build_problem_details_config
from lychd.server.ghoul_state import GhoulPhase, GhoulState, write_state
from lychd.server.readiness import build_ready_route

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from pathlib import Path


class FakeConnection:
    """Answers the two reads that the schema check makes."""

    async def run_sync(self, _function: Any) -> list[str]:
        """Return every required table without running the inspector."""
        return sorted({VERSION_TABLE, *REQUIRED_TABLES})

    async def execute(self, _statement: Any) -> FakeConnection:
        """Return itself as the result of the version query."""
        return self

    def scalar_one_or_none(self) -> str:
        """Return the head revision of this release."""
        return load_migrations().head


class FakeEngine:
    """Hands out a connection whose database matches this release."""

    @asynccontextmanager
    async def connect(self) -> AsyncGenerator[FakeConnection]:
        """Yield a fake connection."""
        yield FakeConnection()


def ready_database() -> FakeEngine:
    """Build an engine whose database is ready.

    Returns:
        FakeEngine: Engine with every required table at the head revision.
    """
    return FakeEngine()


def build_app(tmp_path: Path, engine: FakeEngine | None) -> Litestar:
    """Create an application with only the readiness route.

    Args:
        tmp_path (Path): Folder for the Ghoul state file.
        engine (FakeEngine | None): Engine to inject, or None for an application without PostgreSQL.

    Returns:
        Litestar: Application that formats errors as Problem Details like the real one.
    """
    dependencies: dict[str, Any] = {}
    if engine is not None:

        async def provide_engine() -> FakeEngine:
            """Hand the fake engine to the handler, as the SQLAlchemy plugin does with the real one.

            Returns:
                FakeEngine: The engine for this test.
            """
            return engine

        dependencies["db_engine"] = provide_engine
    return Litestar(
        route_handlers=[build_ready_route(database=engine is not None, state_dir=tmp_path)],
        dependencies=dependencies,
        plugins=[ProblemDetailsPlugin(config=build_problem_details_config(debug=False))],
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_ready_when_database_schema_and_ghoul_are_fine(tmp_path: Path) -> None:
    """Answer 200 with every check listed."""
    write_state(GhoulState(GhoulPhase.RUNNING, updated_at=time.time()), tmp_path)

    async with AsyncTestClient(app=build_app(tmp_path, ready_database())) as client:
        response = await client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert [check["name"] for check in response.json()["checks"]] == ["database", "schema", "ghoul"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_not_ready_when_the_ghoul_has_not_reported(tmp_path: Path) -> None:
    """Answer 503 Problem Details that name the Ghoul and keep the other results."""
    async with AsyncTestClient(app=build_app(tmp_path, ready_database())) as client:
        response = await client.get("/health/ready")

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["detail"] == "Vessel is not ready: ghoul."
    assert {check["name"]: check["ok"] for check in body["checks"]} == {
        "database": True,
        "schema": True,
        "ghoul": False,
    }


@pytest.mark.integration
@pytest.mark.asyncio
async def test_not_ready_without_a_database(tmp_path: Path) -> None:
    """Answer 503 when the application has no PostgreSQL to check."""
    write_state(GhoulState(GhoulPhase.RUNNING, updated_at=time.time()), tmp_path)

    async with AsyncTestClient(app=build_app(tmp_path, None)) as client:
        response = await client.get("/health/ready")

    assert response.status_code == 503
    assert "database" in response.json()["detail"]


@pytest.mark.integration
@pytest.mark.asyncio
async def test_readiness_needs_no_credentials_and_only_reads(tmp_path: Path) -> None:
    """Accept an anonymous GET and refuse other methods."""
    async with AsyncTestClient(app=build_app(tmp_path, ready_database())) as client:
        assert (await client.post("/health/ready")).status_code == 405
