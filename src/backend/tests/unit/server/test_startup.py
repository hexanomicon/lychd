"""Verify that Vessel refuses to start on a database it cannot use."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import TYPE_CHECKING, Any

import pytest

from lychd.db.schema import REQUIRED_TABLES, VERSION_TABLE, load_migrations
from lychd.server.startup import StartupError, require_ready_schema

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator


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
    """Hands out one fake connection, or fails like an unreachable database."""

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


@pytest.mark.unit
@pytest.mark.asyncio
async def test_matching_database_lets_startup_continue() -> None:
    """Return without an error for a database at the head revision with every table."""
    engine = FakeEngine(FakeConnection({VERSION_TABLE, *REQUIRED_TABLES}, load_migrations().head))

    await require_ready_schema(engine)  # type: ignore[arg-type]


@pytest.mark.unit
@pytest.mark.asyncio
async def test_unmigrated_database_stops_startup_with_the_next_step() -> None:
    """Refuse an empty database and tell the operator to run the migration job."""
    engine = FakeEngine(FakeConnection(set(), None))

    with pytest.raises(StartupError, match="lychd db prepare"):
        await require_ready_schema(engine)  # type: ignore[arg-type]


@pytest.mark.unit
@pytest.mark.asyncio
async def test_unreachable_database_stops_startup_without_leaking_details() -> None:
    """Name the error class only, so that a connection string or password never reaches the log."""
    engine = FakeEngine(error=OSError("postgresql://lychd_runtime:hunter2@db refused"))

    with pytest.raises(StartupError) as error:
        await require_ready_schema(engine)  # type: ignore[arg-type]

    assert "OSError" in str(error.value)
    assert "hunter2" not in str(error.value)
