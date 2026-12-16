"""Verify the database settings used to build a PostgreSQL connection URL."""

import pytest

from lychd.config.db import DatabaseSettings, build_database_config


@pytest.mark.unit
def test_database_url_enables_postgres_without_a_profile() -> None:
    """Select asyncpg and preserve the destination from the supplied URL."""
    config = build_database_config(DatabaseSettings(url="postgresql://worker@db.example:6432/catalog"))

    assert config is not None
    assert config.connection_string == "postgresql+asyncpg://worker@db.example:6432/catalog"


@pytest.mark.unit
def test_managed_database_enables_postgres_from_connection_fields() -> None:
    """Connect to managed PostgreSQL through the default fields without a profile."""
    config = build_database_config(DatabaseSettings(managed=True))

    assert config is not None
    assert config.connection_string == "postgresql+asyncpg://lich@localhost:5432/lychd"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        (DatabaseSettings(), False),
        (DatabaseSettings(managed=True), True),
        (DatabaseSettings(host="db.example"), True),
        (DatabaseSettings(profile="postgres"), True),
        (DatabaseSettings(profile="memory", managed=True), False),
        (DatabaseSettings(url="postgresql://lich@db.example/lychd"), False),
    ],
)
def test_uses_connection_fields(settings: DatabaseSettings, expected: bool) -> None:  # noqa: FBT001
    """Enable field-based connections only when nothing disables PostgreSQL or replaces the fields."""
    assert settings.uses_connection_fields is expected
