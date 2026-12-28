"""Verify the schema check that Vessel runs before it serves requests."""

from __future__ import annotations

from typing import Any

import pytest
from sqlalchemy.exc import ProgrammingError

from lychd.db.schema import (
    REQUIRED_TABLES,
    VERSION_TABLE,
    Migrations,
    SchemaState,
    check_schema,
    evaluate_schema,
    load_migrations,
)

MIGRATIONS = Migrations(head="0002", known=frozenset({"0001", "0002"}))
ALL_TABLES = {VERSION_TABLE, *REQUIRED_TABLES}


@pytest.mark.unit
def test_matching_revision_and_tables_are_ready() -> None:
    """Accept a database at the head revision with every required table."""
    check = evaluate_schema("0002", ALL_TABLES, MIGRATIONS)

    assert check.ready
    assert check.state is SchemaState.READY


@pytest.mark.unit
@pytest.mark.parametrize(
    ("stored", "tables"),
    [(None, set[str]()), (None, {VERSION_TABLE}), ("0002", set(REQUIRED_TABLES))],
)
def test_database_without_a_revision_is_not_migrated(stored: str | None, tables: set[str]) -> None:
    """Report an empty database, an empty version table and a missing version table the same way."""
    check = evaluate_schema(stored, tables, MIGRATIONS)

    assert check.state is SchemaState.NOT_MIGRATED
    assert "lychd db prepare" in check.message


@pytest.mark.unit
def test_unknown_revision_is_refused() -> None:
    """Stop on a revision from a newer release instead of guessing."""
    check = evaluate_schema("9999", ALL_TABLES, MIGRATIONS)

    assert check.state is SchemaState.UNKNOWN_REVISION
    assert "9999" in check.message


@pytest.mark.unit
def test_older_revision_is_behind_and_never_migrated_here() -> None:
    """Say that the migration job must run, because a normal start never migrates."""
    check = evaluate_schema("0001", ALL_TABLES, MIGRATIONS)

    assert check.state is SchemaState.BEHIND
    assert "never migrates" in check.message


@pytest.mark.unit
def test_matching_revision_does_not_prove_the_tables_exist() -> None:
    """Name the missing tables even when the revision is right."""
    tables = ALL_TABLES - {"queue_task", "queue_maintenance"}

    check = evaluate_schema("0002", tables, MIGRATIONS)

    assert check.state is SchemaState.MISSING_TABLES
    assert "queue_maintenance, queue_task" in check.message


@pytest.mark.unit
def test_release_migrations_have_one_head_that_is_known() -> None:
    """Read the real scripts and confirm that the head belongs to the known revisions."""
    migrations = load_migrations()

    assert migrations.head in migrations.known
    assert "0001_queue_tables" in migrations.known


@pytest.mark.unit
def test_load_migrations_refuses_two_heads(tmp_path: Any) -> None:
    """Refuse a history that has branched, because the expected revision would be ambiguous."""
    versions = tmp_path / "versions"
    versions.mkdir()
    for name in ("a", "b"):
        (versions / f"{name}.py").write_text(f'revision = "{name}"\ndown_revision = None\n', encoding="utf-8")

    with pytest.raises(ValueError, match="one migration head"):
        load_migrations(tmp_path)


class _Result:
    def __init__(self, value: str | None) -> None:
        self.value = value

    def scalar_one_or_none(self) -> str | None:
        return self.value


class _FakeConnection:
    """Stand-in for an async connection that answers the two reads the check makes."""

    def __init__(self, tables: set[str], revision: str | None, error: Exception | None = None) -> None:
        self.tables = tables
        self.revision = revision
        self.error = error
        self.statements: list[str] = []

    async def run_sync(self, _function: Any) -> list[str]:
        return sorted(self.tables)

    async def execute(self, statement: Any) -> _Result:
        self.statements.append(str(statement))
        if self.error is not None:
            raise self.error
        return _Result(self.revision)


@pytest.mark.unit
@pytest.mark.asyncio
async def test_check_schema_reads_the_version_and_evaluates_it() -> None:
    """Return ready for a database that matches the supplied migrations."""
    connection = _FakeConnection(ALL_TABLES, "0002")

    check = await check_schema(connection, MIGRATIONS)  # type: ignore[arg-type]

    assert check.ready
    assert len(connection.statements) == 1
    assert connection.statements[0].lstrip().upper().startswith("SELECT")


@pytest.mark.unit
@pytest.mark.asyncio
async def test_check_schema_skips_the_version_read_when_the_table_is_missing() -> None:
    """Avoid a failing query on an empty database and report it as not migrated."""
    connection = _FakeConnection(set(), None)

    check = await check_schema(connection, MIGRATIONS)  # type: ignore[arg-type]

    assert check.state is SchemaState.NOT_MIGRATED
    assert connection.statements == []


@pytest.mark.unit
@pytest.mark.asyncio
async def test_check_schema_reports_a_permission_error_without_its_text() -> None:
    """Show the error class only, so that SQL and parameters never reach the operator or a log."""
    denied = ProgrammingError("SELECT secret", {"password": "hunter2"}, Exception("permission denied"))
    connection = _FakeConnection({VERSION_TABLE}, None, error=denied)

    check = await check_schema(connection, MIGRATIONS)  # type: ignore[arg-type]

    assert check.state is SchemaState.UNREADABLE
    assert "Exception" in check.message
    assert "hunter2" not in check.message
    assert "SELECT secret" not in check.message


@pytest.mark.unit
@pytest.mark.asyncio
async def test_check_schema_loads_this_releases_migrations_by_default() -> None:
    """Compare with the real scripts when the caller supplies none."""
    head = load_migrations().head
    connection = _FakeConnection(ALL_TABLES, head)

    check = await check_schema(connection)  # type: ignore[arg-type]

    assert check.ready
