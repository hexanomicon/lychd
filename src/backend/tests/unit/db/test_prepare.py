"""Verify how the table owner's connection is built, without a database."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from sqlalchemy.engine import make_url

from lychd.config.db import DatabaseSettings
from lychd.config.secret_files import SecretFileError
from lychd.db.prepare import build_owner_config

if TYPE_CHECKING:
    from pathlib import Path


def _settings() -> DatabaseSettings:
    """Build settings that name the owner role and its password file.

    Returns:
        DatabaseSettings: Settings for a database on another host.
    """
    return DatabaseSettings(
        host="db",
        port=5433,
        user="lychd_owner",
        database="lychd",
        password_secret="lychd_db_owner_password",  # noqa: S106 - The name of a secret file.
    )


@pytest.mark.unit
def test_owner_connection_uses_the_role_and_the_password_file(tmp_path: Path) -> None:
    """Read the password from the named secret file and take the other fields from the settings."""
    (tmp_path / "lychd_db_owner_password").write_text("s3cret\n", encoding="utf-8")

    config = build_owner_config(_settings(), tmp_path)

    url = make_url(config.connection_string or "")
    assert (url.drivername, url.username, url.password) == ("postgresql+asyncpg", "lychd_owner", "s3cret")
    assert (url.host, url.port, url.database) == ("db", 5433, "lychd")


@pytest.mark.unit
def test_owner_connection_points_at_the_shipped_migrations(tmp_path: Path) -> None:
    """Run the migrations that ship with this release, with the version table the schema check reads."""
    (tmp_path / "lychd_db_owner_password").write_text("x", encoding="utf-8")

    alembic = build_owner_config(_settings(), tmp_path).alembic_config

    assert alembic is not None
    assert alembic.version_table_name == "lychd_db_version"
    assert alembic.script_location.endswith("migrations")


@pytest.mark.unit
def test_missing_owner_password_file_is_refused(tmp_path: Path) -> None:
    """Fail with the secret file error when the owner's password file is not mounted."""
    with pytest.raises(SecretFileError):
        build_owner_config(_settings(), tmp_path)
