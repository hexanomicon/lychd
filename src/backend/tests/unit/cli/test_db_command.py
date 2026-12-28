"""Verify the ``lychd db prepare`` command without a database."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from click.testing import CliRunner
from sqlalchemy.exc import OperationalError

from lychd.cli.commands import cli
from lychd.config.secret_files import SecretFileError

if TYPE_CHECKING:
    from lychd.config.db import DatabaseSettings


def _patch_prepare(monkeypatch: pytest.MonkeyPatch, result: str | BaseException) -> list[DatabaseSettings]:
    """Replace the migration job and record the settings it receives.

    Args:
        monkeypatch (pytest.MonkeyPatch): Applies the replacement for one test.
        result (str | BaseException): Revision to return, or the error to raise.

    Returns:
        list[DatabaseSettings]: Settings of each call.
    """
    calls: list[DatabaseSettings] = []

    def fake(settings: DatabaseSettings) -> str:
        calls.append(settings)
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr("lychd.db.prepare.prepare_database", fake)
    return calls


@pytest.mark.unit
def test_prepare_prints_the_revision(monkeypatch: pytest.MonkeyPatch) -> None:
    """Report the revision that the database reached."""
    calls = _patch_prepare(monkeypatch, "0001_queue_tables")

    result = CliRunner().invoke(cli, ["db", "prepare"])

    assert result.exit_code == 0
    assert "The database is at revision 0001_queue_tables." in result.output
    assert len(calls) == 1


@pytest.mark.unit
def test_prepare_reports_an_unusable_password_file(monkeypatch: pytest.MonkeyPatch) -> None:
    """Show the secret file error and exit non-zero."""
    _patch_prepare(monkeypatch, SecretFileError("Secret file 'lychd_db_owner_password' was not found."))

    result = CliRunner().invoke(cli, ["db", "prepare"])

    assert result.exit_code != 0
    assert "lychd_db_owner_password" in result.output


@pytest.mark.unit
def test_prepare_failure_names_the_error_class_and_never_the_connection(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the SQL, parameters and password out of the message."""
    error = OperationalError(
        "SELECT 1", {"password": "hunter2"}, OSError("postgresql://lychd_owner:hunter2@db refused")
    )
    _patch_prepare(monkeypatch, error)

    result = CliRunner().invoke(cli, ["db", "prepare"])

    assert result.exit_code != 0
    assert "OSError" in result.output
    assert "hunter2" not in result.output
    assert "SELECT 1" not in result.output


@pytest.mark.unit
def test_db_group_is_listed_in_the_cli_help() -> None:
    """Make the command discoverable from `lychd --help`."""
    assert "db" in CliRunner().invoke(cli, ["--help"]).output
