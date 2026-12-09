"""Verify the database settings used to build a PostgreSQL connection URL."""

import pytest

from lychd.config.db import DatabaseSettings, build_database_config


@pytest.mark.unit
def test_database_url_enables_postgres_without_a_profile() -> None:
    """Select asyncpg and preserve the destination from the supplied URL."""
    config = build_database_config(DatabaseSettings(url="postgresql://worker@db.example:6432/catalog"))

    assert config is not None
    assert config.connection_string == "postgresql+asyncpg://worker@db.example:6432/catalog"
