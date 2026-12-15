"""Exercise Alembic with default and custom migration settings."""

from pathlib import Path
from shutil import copytree

import pytest
from advanced_alchemy.alembic.commands import AlembicCommands

from lychd.config.components.constants import MIGRATIONS_DIR
from lychd.config.components.db import DatabaseSettings, build_database_config


@pytest.mark.integration
@pytest.mark.parametrize("custom_migrations", [False, True], ids=["packaged", "custom"])
def test_postgres_upgrade_creates_queue_schema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], *, custom_migrations: bool
) -> None:
    """Generate a PostgreSQL upgrade from outside the repository.

    Args:
        tmp_path (Path): Working directory outside the repository.
        monkeypatch (pytest.MonkeyPatch): Changes the working directory for the test.
        capsys (pytest.CaptureFixture[str]): Captures the offline SQL written to stdout.
        custom_migrations (bool): Whether to override the packaged migration settings.
    """
    monkeypatch.chdir(tmp_path)
    settings = DatabaseSettings(host="127.0.0.1")
    if custom_migrations:
        settings.migration_config = tmp_path / "custom.ini"
        settings.migration_config.write_text("[alembic]\n", encoding="utf-8")
        settings.migration_path = copytree(MIGRATIONS_DIR, tmp_path / "custom_migrations")
        settings.migration_ddl_version_table = "custom_db_version"

    config = build_database_config(settings)

    commands = AlembicCommands(config)
    if custom_migrations:
        assert commands.config.config_file_name == str(settings.migration_config)
        assert commands.config.get_main_option("script_location") == str(settings.migration_path)
    commands.upgrade(sql=True)

    sql = capsys.readouterr().out
    for table in (
        "custom_db_version" if custom_migrations else "lychd_db_version",
        "queue_task",
        "queue_task_event_history",
        "queue_maintenance",
        "queue_task_reservation",
    ):
        assert f"CREATE TABLE {table} (" in sql
