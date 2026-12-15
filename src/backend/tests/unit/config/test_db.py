"""Verify PostgreSQL connection and pool configuration."""

from pathlib import Path
from secrets import token_urlsafe

import pytest
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

from lychd.config.components.db import DatabaseSettings, build_database_config


@pytest.mark.unit
def test_database_url_selects_asyncpg() -> None:
    """Select asyncpg and preserve the destination from the supplied URL."""
    settings = DatabaseSettings(url="postgresql://worker@db.example:6432/catalog", host="unused.example")
    config = build_database_config(settings)

    assert config.connection_string == "postgresql+asyncpg://worker@db.example:6432/catalog"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("url", "argument", "expected"),
    [
        ("postgresql://db.example/catalog?sslmode=verify-full", "ssl", "verify-full"),
        ("postgresql:///catalog?host=/var/run/postgresql", "host", "/var/run/postgresql"),
        ("postgresql:///catalog?host=/var/run/postgresql&port=6432", "port", 6432),
        ("postgresql:///catalog?host=db-a:5432&host=db-b:6432", "port", [5432, 6432]),
    ],
    ids=["sslmode", "unix-socket", "unix-socket-port", "fallback-hosts"],
)
def test_database_url_reaches_asyncpg(url: str, argument: str, expected: object) -> None:
    """Pass standard PostgreSQL connection options through to asyncpg.

    Args:
        url (str): Operator-supplied connection URL.
        argument (str): Argument the SQLAlchemy dialect passes to asyncpg.
        expected (object): Parsed value expected by the driver.
    """
    config = build_database_config(DatabaseSettings(url=url))
    assert config.connection_string is not None
    _, kwargs = config.get_engine().dialect.create_connect_args(make_url(config.connection_string))

    assert kwargs[argument] == expected
    assert "sslmode" not in kwargs


@pytest.mark.unit
@pytest.mark.parametrize(
    "url",
    [
        "postgresql://operator:test-password@/catalog",
        "postgresql://operator:test-password@db.example:0/catalog",
        "postgresql://operator:test-password@db.example:65536/catalog",
        "postgresql://operator:test-password@/catalog?host=db-a:5432&host=db-b:65536",
        "postgresql://operator:test-password@db.example/catalog?sslmode=require&ssl=disable",
    ],
    ids=["missing-host", "zero-port", "out-of-range-port", "fallback-port", "conflicting-ssl"],
)
def test_database_rejects_invalid_url_without_exposing_credentials(url: str) -> None:
    """Fail during configuration when the address or SSL options cannot be used.

    Args:
        url (str): Invalid connection URL containing a secret.
    """
    with pytest.raises(ValueError, match=r"server\.database\.url") as error:
        build_database_config(DatabaseSettings(url=url))

    assert "test-password" not in str(error.value)


@pytest.mark.unit
@pytest.mark.parametrize("host", [" ", "/var/run/postgresql"], ids=["blank", "socket-path"])
def test_database_rejects_invalid_tcp_host(host: str) -> None:
    """Reject host values that would render an invalid or misleading connection URL.

    Args:
        host (str): Value supplied in the separate TCP host field.
    """
    with pytest.raises(ValueError, match=r"server\.database\.host"):
        build_database_config(DatabaseSettings(host=host))


@pytest.mark.unit
def test_database_serialization_excludes_credentials() -> None:
    """Exclude both password inputs when serializing settings for inspection."""
    test_password = token_urlsafe(16)
    settings = DatabaseSettings(url=f"postgresql://operator:{test_password}@db.example/catalog", password=test_password)

    assert {"url", "password"}.isdisjoint(settings.model_dump())
    assert test_password not in repr(settings)


@pytest.mark.unit
def test_database_uses_password_file_with_url(tmp_path: Path) -> None:
    """Supply the PostgreSQL password separately from the connection URL.

    Args:
        tmp_path (Path): Temporary location for the credential file.
    """
    credential = tmp_path / "database-password"
    expected_password = token_urlsafe(16) + " @"
    credential.write_text(expected_password + "\n", encoding="utf-8")
    address = "postgresql://worker@db.example:6432/catalog"

    config = build_database_config(DatabaseSettings(url=address, password_file=credential))

    assert config.connection_string is not None
    assert make_url(config.connection_string).password == expected_password
    with pytest.raises(ValueError, match=r"server\.database\.password_file conflicts"):
        build_database_config(
            DatabaseSettings(url=address.replace("worker@", "worker:inline@"), password_file=credential)
        )


@pytest.mark.unit
def test_database_can_use_unpooled_connections() -> None:
    """Build an unpooled async engine even when the settings include queue pool options."""
    config = build_database_config(DatabaseSettings(host="127.0.0.1", pool_disabled=True, pool_size=8))

    assert config.connection_string == "postgresql+asyncpg://lich@127.0.0.1:5432/lychd"
    assert isinstance(config.get_engine().pool, NullPool)
