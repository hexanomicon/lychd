"""Check that the database holds the schema this release expects, without changing it."""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Final

from lychd.config.constants import APP_NAME

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncConnection

MIGRATIONS_DIR: Final = Path(__file__).resolve().parent / "migrations"
VERSION_TABLE: Final = f"{APP_NAME}_db_version"
REQUIRED_TABLES: Final = frozenset(
    {"queue_task", "queue_task_event_history", "queue_maintenance", "queue_task_reservation"}
)


class SchemaState(StrEnum):
    """Outcome of comparing the database with the migrations that ship with this release."""

    READY = "ready"
    NOT_MIGRATED = "not_migrated"
    UNKNOWN_REVISION = "unknown_revision"
    BEHIND = "behind"
    MISSING_TABLES = "missing_tables"
    UNREADABLE = "unreadable"


@dataclass(frozen=True, slots=True)
class SchemaCheck:
    """Result of one schema check.

    Attributes:
        state (SchemaState): Which situation was found.
        message (str): Explanation for the operator, including what to do next. It never holds a secret.
    """

    state: SchemaState
    message: str

    @property
    def ready(self) -> bool:
        """Whether Vessel may serve requests with this schema.

        Returns:
            bool: True only for the `ready` state.
        """
        return self.state is SchemaState.READY


@dataclass(frozen=True, slots=True)
class Migrations:
    """The revisions that ship with this release.

    Attributes:
        head (str): The newest revision, which a migrated database must be at.
        known (frozenset[str]): Every revision this release can recognize, including the head.
    """

    head: str
    known: frozenset[str]


def load_migrations(location: Path = MIGRATIONS_DIR) -> Migrations:
    """Read the revision history from the migration scripts.

    Args:
        location (Path): Folder that holds the Alembic `versions` directory.

    Returns:
        Migrations: The head revision and every known revision.

    Raises:
        ValueError: The scripts do not have exactly one head.
    """
    from alembic.script import ScriptDirectory

    script = ScriptDirectory(str(location))
    heads = script.get_heads()
    if len(heads) != 1:
        msg = f"Expected one migration head, found {len(heads)}."
        raise ValueError(msg)
    known = frozenset(revision.revision for revision in script.walk_revisions())
    return Migrations(head=heads[0], known=known)


def evaluate_schema(stored_revision: str | None, tables: Collection[str], migrations: Migrations) -> SchemaCheck:
    """Compare what the database holds with what this release expects.

    Args:
        stored_revision (str | None): Revision in the version table, or None when the table is missing or empty.
        tables (Collection[str]): Names of the tables in the database.
        migrations (Migrations): Revisions that ship with this release.

    Returns:
        SchemaCheck: `ready` when the revision is the head and every required table exists, otherwise the
            first problem found and what to do about it.
    """
    if VERSION_TABLE not in tables or stored_revision is None:
        return SchemaCheck(
            SchemaState.NOT_MIGRATED,
            f"The database has no revision in {VERSION_TABLE}. It has not been migrated. "
            "Run the migration job (lychd db prepare) as the table owner.",
        )
    if stored_revision not in migrations.known:
        return SchemaCheck(
            SchemaState.UNKNOWN_REVISION,
            f"The database is at revision {stored_revision}, which this release does not know. "
            "It may belong to a newer release. Start the release that matches it or restore a matching backup.",
        )
    if stored_revision != migrations.head:
        return SchemaCheck(
            SchemaState.BEHIND,
            f"The database is at revision {stored_revision} and this release needs {migrations.head}. "
            "Vessel never migrates on start. Run the approved migration job (lychd db prepare).",
        )
    missing = sorted(REQUIRED_TABLES.difference(tables))
    if missing:
        return SchemaCheck(
            SchemaState.MISSING_TABLES,
            f"The database claims revision {stored_revision} but lacks the tables {', '.join(missing)}. "
            "A matching revision alone does not prove the tables exist. Restore a backup or repair it by hand.",
        )
    return SchemaCheck(SchemaState.READY, f"The database is at revision {stored_revision}.")


async def check_schema(connection: AsyncConnection, migrations: Migrations | None = None) -> SchemaCheck:
    """Read the revision and the table names with the runtime role and evaluate them.

    The function only reads. It never creates a table, runs a migration or changes a role.

    Args:
        connection (AsyncConnection): Open connection that belongs to the role Vessel runs as.
        migrations (Migrations | None): Revisions to compare with. Omission reads this release's scripts.

    Returns:
        SchemaCheck: The result. A database error becomes `unreadable` with the error's class name only.
    """
    from sqlalchemy import inspect, text
    from sqlalchemy.exc import SQLAlchemyError

    expected = migrations or load_migrations()
    try:
        tables = set(await connection.run_sync(lambda sync: inspect(sync).get_table_names()))
        stored: str | None = None
        if VERSION_TABLE in tables:
            # The name is a module constant, never user input.
            result = await connection.execute(text(f'SELECT version_num FROM "{VERSION_TABLE}"'))  # noqa: S608
            stored = result.scalar_one_or_none()
    except SQLAlchemyError as error:
        reason = _error_reason(error)
        return SchemaCheck(
            SchemaState.UNREADABLE,
            f"The schema could not be read ({reason}). Check that PostgreSQL is reachable and that the "
            "runtime role may read the version table.",
        )
    return evaluate_schema(stored, tables, expected)


def _error_reason(error: Exception) -> str:
    """Name the error's class without its message, which may contain SQL or parameters.

    Args:
        error (Exception): Error raised while reading the schema.

    Returns:
        str: The class name of the driver error when there is one, otherwise of the error itself.
    """
    from sqlalchemy.exc import DBAPIError

    if isinstance(error, DBAPIError) and error.orig is not None:
        return type(error.orig).__name__
    return type(error).__name__
