"""Verify the database settings and how they become a PostgreSQL connection."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from lychd.config.db import DatabaseSettings, build_database_config
from lychd.config.secret_files import MissingSecretError, SecretFileError


def _secrets(tmp_path: Path, name: str = "lychd_db_password", value: str = "s3cret") -> Path:
    """Write one secret file and return the folder that holds it.

    Args:
        tmp_path (Path): Folder for the secret files.
        name (str): File name.
        value (str): Content of the file.

    Returns:
        Path: The folder.
    """
    (tmp_path / name).write_text(f"{value}\n", encoding="utf-8")
    return tmp_path


@pytest.mark.unit
def test_connection_takes_the_role_and_the_password_file(tmp_path: Path) -> None:
    """Build the asyncpg URL from the settings, and read the password from the named file."""
    settings = DatabaseSettings(host="db.example", port=6432, user="lychd_runtime", database="catalog")
    settings.password_secret = "runtime_pw"  # noqa: S105 - The name of a secret file.

    config = build_database_config(settings, _secrets(tmp_path, "runtime_pw", "from-file"))

    assert config is not None
    assert config.connection_string == "postgresql+asyncpg://lychd_runtime:from-file@db.example:6432/catalog"


@pytest.mark.unit
@pytest.mark.parametrize("name", ["password", "url"])
def test_a_credential_in_the_settings_is_refused(name: str) -> None:
    """Refuse a password or a URL, say where the password goes, and never print the value."""
    with pytest.raises(ValidationError, match=rf"server\.database\.{name} is not accepted") as error:
        DatabaseSettings.model_validate({name: "postgresql://lich:hunter2@db.example/lychd"})

    assert "password_secret" in str(error.value)
    assert "hunter2" not in str(error.value)


@pytest.mark.unit
def test_a_credential_in_the_environment_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """Refuse the variables that used to carry a password or a URL."""
    from lychd.config.settings import Settings

    monkeypatch.setenv("SERVER__DATABASE__PASSWORD", "hunter2")

    with pytest.raises(ValidationError, match="not accepted") as error:
        Settings()

    assert "hunter2" not in str(error.value)


@pytest.mark.unit
def test_a_missing_password_file_stops_the_configuration(tmp_path: Path) -> None:
    """Name the missing file instead of connecting without a password."""
    with pytest.raises(MissingSecretError, match="lychd_db_password"):
        build_database_config(DatabaseSettings(profile="postgres"), tmp_path)


@pytest.mark.unit
def test_an_empty_password_file_stops_the_configuration(tmp_path: Path) -> None:
    """Refuse an empty file, which would mean a connection without a password."""
    with pytest.raises(SecretFileError, match="empty"):
        build_database_config(DatabaseSettings(profile="postgres"), _secrets(tmp_path, value=""))


@pytest.mark.unit
def test_no_file_is_read_when_postgres_is_off(tmp_path: Path) -> None:
    """Return no configuration for the memory profile or default settings, without touching the folder."""
    missing = tmp_path / "absent"

    assert build_database_config(DatabaseSettings(profile="memory", host="db.example"), missing) is None
    assert build_database_config(DatabaseSettings(), missing) is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        (DatabaseSettings(), False),
        (DatabaseSettings(host="db.example"), True),
        (DatabaseSettings(password_secret="other"), True),  # noqa: S106 - The name of a secret file.
        (DatabaseSettings(profile="postgres"), True),
        (DatabaseSettings(profile="memory", host="db.example"), False),
    ],
)
def test_uses_connection_fields(settings: DatabaseSettings, expected: bool) -> None:  # noqa: FBT001
    """Enable PostgreSQL only when a profile or a connection setting asks for it and nothing disables it."""
    assert settings.uses_connection_fields is expected
