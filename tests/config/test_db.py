"""Exercise the Alembic environment through LychD's PostgreSQL configuration."""

from pathlib import Path

import pytest
from advanced_alchemy.alembic.commands import AlembicCommands

from lychd.config.db import DatabaseSettings, build_database_config


@pytest.mark.integration
def test_postgres_migrations_emit_version_table_sql(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Find the bundled migration environment from outside the repository.

    With the PostgreSQL profile selected, Alembic's offline `ensure_version`
    must print `CREATE TABLE lychd_db_version`, the table that tracks applied
    migration revisions. The test needs no running PostgreSQL server.

    Args:
        tmp_path: Directory to use as an unrelated working directory.
        monkeypatch: Fixture for changing the working directory.
        capsys: Fixture for capturing offline SQL written to stdout.
    """
    monkeypatch.chdir(tmp_path)
    config = build_database_config(DatabaseSettings(profile="postgres"))
    assert config is not None

    AlembicCommands(config).ensure_version(sql=True)

    assert "CREATE TABLE lychd_db_version" in capsys.readouterr().out
