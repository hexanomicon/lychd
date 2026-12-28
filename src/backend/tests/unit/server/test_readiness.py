"""Verify the checks behind GET /health/ready."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import pytest

from lychd.db.schema import REQUIRED_TABLES, VERSION_TABLE, load_migrations
from lychd.server.ghoul_state import GhoulPhase, GhoulState, write_state
from lychd.server.readiness import ReadinessCheck, check_database, check_ghoul, to_response

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from pathlib import Path


class FakeConnection:
    """Answers the two reads that the schema check makes."""

    def __init__(self, tables: set[str], revision: str | None) -> None:
        """Store the table names and the revision to report."""
        self.tables = tables
        self.revision = revision

    async def run_sync(self, _function: Any) -> list[str]:
        """Return the table names without running the inspector."""
        return sorted(self.tables)

    async def execute(self, _statement: Any) -> FakeConnection:
        """Return itself as the result of the version query."""
        return self

    def scalar_one_or_none(self) -> str | None:
        """Return the stored revision."""
        return self.revision


class FakeEngine:
    """Hands out one fake connection, or fails the way an unreachable database does."""

    def __init__(self, connection: FakeConnection | None = None, error: BaseException | None = None) -> None:
        """Store the connection to hand out or the error to raise."""
        self.connection = connection
        self.error = error

    @asynccontextmanager
    async def connect(self) -> AsyncGenerator[FakeConnection]:
        """Yield the connection, or raise the configured error."""
        if self.error is not None:
            raise self.error
        assert self.connection is not None
        yield self.connection


def ready_database() -> FakeEngine:
    """Build an engine whose database matches this release.

    Returns:
        FakeEngine: Engine with every required table at the head revision.
    """
    return FakeEngine(FakeConnection({VERSION_TABLE, *REQUIRED_TABLES}, load_migrations().head))


@pytest.mark.unit
@pytest.mark.asyncio
async def test_reachable_database_with_matching_schema_is_ready() -> None:
    """Report both the database and the schema as fine."""
    checks = await check_database(ready_database())  # type: ignore[arg-type]

    assert [(check.name, check.ok) for check in checks] == [("database", True), ("schema", True)]


@pytest.mark.unit
@pytest.mark.asyncio
async def test_missing_engine_means_postgresql_is_not_configured() -> None:
    """Report a Vessel without PostgreSQL as not ready."""
    checks = await check_database(None)

    assert [(check.name, check.ok) for check in checks] == [("database", False)]
    assert "not configured" in checks[0].message


@pytest.mark.unit
@pytest.mark.asyncio
async def test_old_schema_is_reported_without_hiding_the_database() -> None:
    """Say the database answered but the schema is not the one this release needs."""
    engine = FakeEngine(FakeConnection({VERSION_TABLE, *REQUIRED_TABLES}, "old"))

    checks = await check_database(engine)  # type: ignore[arg-type]

    assert [(check.name, check.ok) for check in checks] == [("database", True), ("schema", False)]


@pytest.mark.unit
@pytest.mark.asyncio
async def test_connection_error_is_reported_without_its_text() -> None:
    """Show the error class only, so that connection details and passwords never leak."""
    engine = FakeEngine(error=OSError("password=hunter2 refused"))

    checks = await check_database(engine)  # type: ignore[arg-type]

    assert [(check.name, check.ok) for check in checks] == [("database", False)]
    assert "OSError" in checks[0].message
    assert "hunter2" not in checks[0].message


@pytest.mark.unit
@pytest.mark.asyncio
async def test_slow_database_times_out() -> None:
    """Stop waiting after the timeout, so that a hung database cannot hang the endpoint."""

    class SlowEngine:
        @asynccontextmanager
        async def connect(self) -> AsyncGenerator[None]:
            """Wait longer than the test's timeout."""
            await asyncio.sleep(5)
            yield

    checks = await check_database(SlowEngine(), timeout=0.01)  # type: ignore[arg-type]

    assert checks[0].ok is False
    assert "timed out" in checks[0].message


@pytest.mark.unit
def test_ghoul_without_a_state_file_is_not_operational(tmp_path: Path) -> None:
    """Report a Ghoul that never reported."""
    check = check_ghoul(tmp_path)

    assert not check.ok
    assert "no state reported" in check.message


@pytest.mark.unit
def test_running_ghoul_with_a_fresh_heartbeat_is_operational(tmp_path: Path) -> None:
    """Report a Ghoul whose supervisor wrote a recent running state."""
    import time

    write_state(GhoulState(GhoulPhase.RUNNING, updated_at=time.time()), tmp_path)

    assert check_ghoul(tmp_path).ok


@pytest.mark.unit
def test_restarting_ghoul_is_named_in_the_message(tmp_path: Path) -> None:
    """Tell the operator which phase the Ghoul is in."""
    import time

    write_state(GhoulState(GhoulPhase.RESTARTING, updated_at=time.time(), restarts=3), tmp_path)

    check = check_ghoul(tmp_path)

    assert not check.ok
    assert "restarting" in check.message


@pytest.mark.unit
def test_all_checks_passing_returns_a_ready_body() -> None:
    """Return status 200 with the status and each check."""
    response = to_response([ReadinessCheck("database", ok=True, message="fine")])

    assert response.status_code == 200
    assert response.content == {"status": "ready", "checks": [{"name": "database", "ok": True, "message": "fine"}]}


@pytest.mark.unit
def test_any_failing_check_returns_service_unavailable_without_raising() -> None:
    """Answer 503 Problem Details that name every failing check and carry all results."""
    response = to_response(
        [ReadinessCheck("database", ok=True, message="ok"), ReadinessCheck("ghoul", ok=False, message="no")]
    )

    assert response.status_code == 503
    assert response.media_type == "application/problem+json"
    assert response.content["detail"] == "Vessel is not ready: ghoul."
    assert response.content["status"] == 503
    assert len(response.content["checks"]) == 2
