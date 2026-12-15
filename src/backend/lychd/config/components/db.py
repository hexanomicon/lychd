"""Validate PostgreSQL settings and build the async SQLAlchemy configuration."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from lychd.config.components.constants import APP_NAME, DEFAULT_POSTGRES_IMAGE, MIGRATIONS_DIR
from lychd.config.utils.credentials import read_credential_file

if TYPE_CHECKING:
    from advanced_alchemy.extensions.litestar import SQLAlchemyAsyncConfig
    from sqlalchemy.engine import URL

MAX_POSTGRES_PORT: Final = 65535


class DatabaseSettings(BaseModel):
    """PostgreSQL connection, pool, and migration settings from [server.database]."""

    model_config = ConfigDict(hide_input_in_errors=True)

    url: str | None = Field(
        default=None,
        min_length=1,
        exclude=True,
        repr=False,
        description="PostgreSQL connection URL. Overrides the individual connection fields.",
    )
    host: str | None = Field(default=None, min_length=1, description="PostgreSQL TCP host when no URL is supplied.")
    port: int = Field(default=5432, ge=1, le=MAX_POSTGRES_PORT)
    user: str = Field(default="lich", min_length=1)
    database: str = Field(default="lychd", min_length=1)
    image: str = Field(default=DEFAULT_POSTGRES_IMAGE, description="Container image for managed PostgreSQL.")
    password_secret: str = Field(
        default="lychd_db_password",
        description="Name of the Podman secret holding the managed PostgreSQL password.",
    )
    password: str | None = Field(default=None, min_length=1, exclude=True, repr=False)
    password_file: Path | None = Field(default=None, description="Absolute path to the PostgreSQL password file.")

    echo: bool = Field(default=False, description="Log SQL statements through SQLAlchemy.")
    echo_pool: bool | Literal["debug"] = Field(
        default=False,
        description="Log pool events. The debug value also logs connection checkouts and returns.",
    )
    pool_disabled: bool = Field(default=False, description="Open a fresh connection for each checkout.")
    pool_size: int = Field(
        default=5, ge=0, description="Connections kept open in the pool. A value of 0 sets no limit."
    )
    max_overflow: int = Field(
        default=10,
        ge=-1,
        description="Extra connections allowed above pool_size. A value of -1 allows unlimited overflow.",
    )
    pool_timeout: int = Field(default=30, ge=0, description="Seconds to wait for a connection from the pool.")
    pool_recycle: int = Field(
        default=300,
        ge=-1,
        description="Seconds before a connection is replaced at checkout. A value of -1 disables recycling.",
    )
    pool_pre_ping: bool = Field(default=True, description="Check that a pooled connection is alive at checkout.")

    migration_config: Path | None = Field(default=None, description="Optional Alembic configuration file.")
    migration_path: Path | None = Field(
        default=None, description="Migration directory. Defaults to packaged migrations."
    )
    migration_ddl_version_table: str = Field(
        default=f"{APP_NAME}_db_version", min_length=1, description="Table that tracks applied Alembic revisions."
    )


def build_database_config(settings: DatabaseSettings) -> SQLAlchemyAsyncConfig:
    """Build database configuration without opening a connection.

    Args:
        settings (DatabaseSettings): Connection URL or host and related fields, pool options, and migration settings.

    Returns:
        SQLAlchemyAsyncConfig: Async PostgreSQL configuration.

    Raises:
        OSError: A configured password file is missing or unreadable.
        ValueError: The address, driver, or password configuration cannot be used with PostgreSQL and asyncpg.
    """
    if settings.url is not None:
        url = _asyncpg_url(settings.url)
    elif settings.host is not None:
        from sqlalchemy.engine import URL

        if any(char.isspace() or char in "/@?#[]" for char in settings.host):
            message = "server.database.host must be a hostname or IP address. Use server.database.url for Unix sockets."
            raise ValueError(message)
        url = URL.create(
            "postgresql+asyncpg",
            username=settings.user,
            password=settings.password,
            host=settings.host,
            port=settings.port,
            database=settings.database,
        )
    else:
        msg = "Configure PostgreSQL with server.database.url or server.database.host in lychd.toml."
        raise ValueError(msg)

    if settings.password_file is not None:
        if settings.password is not None or url.password is not None or {"password", "passfile"} & url.query.keys():
            message = "server.database.password_file conflicts with another configured PostgreSQL password source"
            raise ValueError(message)
        url = url.set(password=read_credential_file(settings.password_file))

    from advanced_alchemy.extensions.litestar import (
        AlembicAsyncConfig,
        AsyncSessionConfig,
        EngineConfig,
        SQLAlchemyAsyncConfig,
    )
    from litestar.serialization import decode_json

    engine_config = EngineConfig(
        hide_parameters=True,
        echo=settings.echo,
        echo_pool=settings.echo_pool,
        json_serializer=_encode_json,
        json_deserializer=decode_json,
    )
    if settings.pool_disabled:
        from sqlalchemy.pool import NullPool

        engine_config.poolclass = NullPool
    else:
        engine_config.pool_size = settings.pool_size
        engine_config.max_overflow = settings.max_overflow
        engine_config.pool_timeout = settings.pool_timeout
        engine_config.pool_recycle = settings.pool_recycle
        engine_config.pool_pre_ping = settings.pool_pre_ping
        engine_config.pool_use_lifo = True

    return SQLAlchemyAsyncConfig(
        connection_string=url.render_as_string(hide_password=False),
        # The server's Problem Details plugin handles repository errors.
        set_default_exception_handler=False,
        before_send_handler="autocommit",
        session_config=AsyncSessionConfig(expire_on_commit=False),
        alembic_config=AlembicAsyncConfig(
            script_config=str(settings.migration_config) if settings.migration_config is not None else "",
            script_location=str(settings.migration_path or MIGRATIONS_DIR),
            version_table_name=settings.migration_ddl_version_table,
        ),
        engine_config=engine_config,
    )


def _asyncpg_url(value: str) -> URL:
    """Normalize a PostgreSQL connection URL to the asyncpg driver.

    Args:
        value (str): Connection URL using postgres, postgresql, or postgresql+asyncpg.

    Returns:
        URL: Parsed connection URL with the asyncpg driver selected.

    Raises:
        ValueError: The URL has an invalid destination, driver, or connection option.
    """
    from sqlalchemy.engine import make_url
    from sqlalchemy.exc import ArgumentError

    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        message = "server.database.url must be a PostgreSQL connection URL"
        raise ValueError(message) from None

    if url.drivername not in {"postgres", "postgresql", "postgresql+asyncpg"}:
        message = "server.database.url must use PostgreSQL with asyncpg"
        raise ValueError(message)

    url = url.set(drivername="postgresql+asyncpg")
    if (sslmode := url.query.get("sslmode")) is not None:
        if "ssl" in url.query or not isinstance(sslmode, str):
            message = "server.database.url must specify only one SSL mode using sslmode or ssl"
            raise ValueError(message)
        # SQLAlchemy passes query options as asyncpg keyword arguments.
        url = url.difference_update_query(["sslmode"]).update_query_dict({"ssl": sslmode})

    try:
        _, options = url.get_dialect()().create_connect_args(url)
        host: str | list[str] | None = options.get("host")
        port: int | str | list[int] | None = options.get("port")
        if isinstance(port, str):
            # With a single query host, the dialect can leave the query port as text.
            port = int(port)
            url = url.difference_update_query(["port"]).set(port=port)
    except (ArgumentError, ValueError):
        message = "server.database.url has invalid PostgreSQL connection options"
        raise ValueError(message) from None

    hosts = host if isinstance(host, list) else [host]
    if any(not entry or (not entry.startswith("/") and any(char.isspace() for char in entry)) for entry in hosts):
        message = "server.database.url must specify a PostgreSQL host or Unix socket"
        raise ValueError(message)

    ports = port if isinstance(port, list) else [port]
    if any(entry is not None and not 1 <= entry <= MAX_POSTGRES_PORT for entry in [url.port, *ports]):
        message = f"server.database.url must use PostgreSQL ports from 1 to {MAX_POSTGRES_PORT}"
        raise ValueError(message)

    return url


def _encode_json(value: Any) -> str:
    """Serialize a supported value as JSON text for asyncpg.

    Args:
        value (Any): Value accepted by Litestar's JSON serializer.

    Returns:
        str: JSON text decoded from the serializer's UTF-8 output.
    """
    from litestar.serialization import encode_json

    # The asyncpg dialect expects text and adds the binary prefix for JSONB itself.
    return encode_json(value).decode("utf-8")
