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
    config = build_database_config(DatabaseSettings(profile="postgres"))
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
