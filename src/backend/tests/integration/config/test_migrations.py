"""Exercise the bundled Alembic environment."""

from pathlib import Path

import pytest
from advanced_alchemy.alembic.commands import AlembicCommands

from lychd.config.db import DatabaseSettings, build_database_config


@pytest.mark.integration
def test_postgres_upgrade_creates_queue_schema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Generate the bundled PostgreSQL upgrade from outside the repository.

    Args:
        tmp_path (Path): Working directory outside the repository.
        monkeypatch (pytest.MonkeyPatch): Changes the working directory for the test.
        capsys (pytest.CaptureFixture[str]): Captures the offline SQL written to stdout.
    """
    monkeypatch.chdir(tmp_path)
    (tmp_path / "lychd_db_password").write_text("not used, offline SQL", encoding="utf-8")
    config = build_database_config(DatabaseSettings(profile="postgres"), tmp_path)
    assert config is not None

    AlembicCommands(config).upgrade(sql=True)

    sql = capsys.readouterr().out
    for table in (
        "lychd_db_version",
        "queue_task",
        "queue_task_event_history",
        "queue_maintenance",
        "queue_task_reservation",
    ):
        assert f"CREATE TABLE {table} (" in sql


@pytest.mark.integration
def test_postgres_upgrade_opens_each_table_to_the_runtime_role_one_by_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Grant per table and per right, with no default privileges and no later revoke.

    Args:
        tmp_path (Path): Working directory outside the repository.
        monkeypatch (pytest.MonkeyPatch): Changes the working directory for the test.
        capsys (pytest.CaptureFixture[str]): Captures the offline SQL written to stdout.
    """
    monkeypatch.chdir(tmp_path)
    (tmp_path / "lychd_db_password").write_text("not used, offline SQL", encoding="utf-8")
    config = build_database_config(DatabaseSettings(profile="postgres"), tmp_path)
    assert config is not None

    AlembicCommands(config).upgrade(sql=True)

    sql = capsys.readouterr().out
    for table in ("queue_task", "queue_task_event_history", "queue_maintenance", "queue_task_reservation"):
        assert f'GRANT SELECT, INSERT, UPDATE, DELETE ON TABLE "{table}" TO "lychd_runtime"' in sql
    assert 'GRANT SELECT ON TABLE "lychd_db_version" TO "lychd_runtime"' in sql
    assert 'INSERT, UPDATE, DELETE ON TABLE "lychd_db_version"' not in sql
    assert "DEFAULT PRIVILEGES" not in sql.upper()
    assert "REVOKE" not in sql.upper()
    assert "GRANT ALL" not in sql.upper()
    assert sql.index("CREATE TABLE queue_task (") < sql.index('ON TABLE "queue_task" TO')
