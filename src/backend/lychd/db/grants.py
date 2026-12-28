"""Build the GRANT statements that give the runtime role access to one table at a time."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from lychd.db.roles import RUNTIME_ROLE

if TYPE_CHECKING:
    from collections.abc import Sequence

# Read and change rows. The runtime role never gets rights over a table's definition.
ROW_PRIVILEGES: Final = ("SELECT", "INSERT", "UPDATE", "DELETE")
_ALLOWED_PRIVILEGES: Final = frozenset(ROW_PRIVILEGES)
_IDENTIFIER: Final = re.compile(r"[a-z_][a-z0-9_]*")


def runtime_grant_sql(table: str, privileges: Sequence[str] = ROW_PRIVILEGES) -> str:
    """Build the statement that gives the runtime role some rights on one table.

    Each table is granted on its own. There are no default privileges, so a table that a migration
    creates stays closed to the runtime role until a migration opens it.

    Args:
        table (str): Table name. It must be a plain lower-case identifier.
        privileges (Sequence[str]): Row-level rights to give. Rights over the table's definition are refused.

    Returns:
        str: The GRANT statement.

    Raises:
        ValueError: The table name is not a plain identifier, or a privilege is not a row-level right.
    """
    if not _IDENTIFIER.fullmatch(table):
        msg = f"{table!r} is not a plain table name."
        raise ValueError(msg)
    if not privileges or not set(privileges) <= _ALLOWED_PRIVILEGES:
        msg = f"Privileges must be a non-empty subset of {', '.join(ROW_PRIVILEGES)}."
        raise ValueError(msg)
    return f'GRANT {", ".join(privileges)} ON TABLE "{table}" TO "{RUNTIME_ROLE}"'


def grant_runtime_access(table: str, privileges: Sequence[str] = ROW_PRIVILEGES) -> None:
    """Grant the runtime role access to a table from inside a migration.

    Args:
        table (str): Table the migration created.
        privileges (Sequence[str]): Row-level rights to give.
    """
    from alembic import op

    op.execute(runtime_grant_sql(table, privileges))
