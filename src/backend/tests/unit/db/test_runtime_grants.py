"""Verify the GRANT statements that give the runtime role access one table at a time."""

from __future__ import annotations

import pytest

from lychd.db.grants import ROW_PRIVILEGES, runtime_grant_sql
from lychd.db.roles import RUNTIME_ROLE


@pytest.mark.unit
def test_grant_names_one_table_and_the_runtime_role() -> None:
    """Grant the row rights on exactly the named table to the runtime role."""
    assert (
        runtime_grant_sql("queue_task")
        == f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "queue_task" TO "{RUNTIME_ROLE}"'
    )


@pytest.mark.unit
def test_version_table_can_be_granted_read_only() -> None:
    """Allow a narrower list so that the version table stays read-only for the runtime role."""
    assert runtime_grant_sql("lychd_db_version", ("SELECT",)).startswith('GRANT SELECT ON TABLE "lychd_db_version"')


@pytest.mark.unit
@pytest.mark.parametrize(
    "table", ["", "Queue", "queue task", 'queue"; DROP TABLE x; --', "queue_task;", "public.queue_task"]
)
def test_table_name_that_is_not_a_plain_identifier_is_refused(table: str) -> None:
    """Refuse a name that could change the statement instead of naming a table."""
    with pytest.raises(ValueError, match="plain table name"):
        runtime_grant_sql(table)


@pytest.mark.unit
@pytest.mark.parametrize("privileges", [(), ("ALL",), ("SELECT", "TRUNCATE"), ("REFERENCES",), ("select",)])
def test_rights_over_the_table_definition_are_refused(privileges: tuple[str, ...]) -> None:
    """Never grant more than row-level rights, so that the runtime role cannot change the schema."""
    with pytest.raises(ValueError, match="subset"):
        runtime_grant_sql("queue_task", privileges)


@pytest.mark.unit
def test_default_rights_are_only_the_row_rights() -> None:
    """Keep the default list to the four row-level rights."""
    assert ROW_PRIVILEGES == ("SELECT", "INSERT", "UPDATE", "DELETE")
