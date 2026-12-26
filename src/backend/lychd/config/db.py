"""Validate PostgreSQL settings and build the optional async SQLAlchemy configuration."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from lychd.config.constants import APP_NAME

if TYPE_CHECKING:
    from advanced_alchemy.extensions.litestar import SQLAlchemyAsyncConfig
    from sqlalchemy.engine import URL

MIGRATIONS_DIR = Path(__file__).resolve().parents[1] / "db" / "migrations"


class DatabaseSettings(BaseModel):
    """PostgreSQL connection and pool settings from [server.database]."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    profile: Literal["memory", "postgres"] | None = Field(
        default=None,
        description=(
            "The memory profile disables PostgreSQL and the postgres profile enables it. "
            "When unset, explicit connection settings enable PostgreSQL."
        ),
    )
    url: str | None = Field(
        default=None,
        repr=False,
        description=(
            "Connection URL normalized to asyncpg. Overrides individual connection fields when PostgreSQL is enabled. "
            "lychd bind rejects it, because it always runs PostgreSQL itself."
        ),
    )
    host: str = Field(
        default="localhost",
        min_length=1,
        description=("Address of PostgreSQL for a Vessel started outside bind. Vessel's container ignores it."),
    )
    port: int = Field(default=5432, ge=1, le=65535, description="TCP port of PostgreSQL on host loopback.")
    user: str = Field(
        default="lich",
        min_length=1,
        description=(
            "Administrator role that a new PostgreSQL database starts with. A Vessel started outside bind "
            "connects as this role. Vessel's container uses a role with fewer rights."
        ),
    )
    database: str = Field(default="lychd", min_length=1, description="Name of the database that Vessel uses.")
    image: str = Field(
        default="docker.io/pgvector/pgvector:pg19",
        description="Container image for PostgreSQL. It must include pgvector.",
    )
    password_secret: str = Field(
        default="lychd_db_password",
        description=(
            "Name of the Podman secret holding the administrator role's password. lychd bind hands it only to "
            "the job that creates the database."
        ),
    )
    password: str | None = Field(default=None, min_length=1, exclude=True, repr=False)

    @property
    def uses_connection_fields(self) -> bool:
        """Whether PostgreSQL is enabled and reached through host, port, user, database and password.

        Returns:
            bool: False for the memory profile, when url is set, or when nothing enables PostgreSQL.
        """
        if self.profile == "memory" or self.url is not None:
            return False
        # Explicit connection settings opt into PostgreSQL even when the profile is omitted.
        return (
            self.profile == "postgres"
            or self.password is not None
            or bool(self.model_fields_set.intersection({"host", "port", "user", "database"}))
        )

    echo: bool = Field(default=False, description="Log SQL statements through SQLAlchemy.")
    echo_pool: bool | Literal["debug"] = Field(
        default=False,
        description="Log pool events. The debug value also logs connection checkouts and returns.",
    )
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
    pool_use_lifo: bool = Field(default=True, description="Check out the most recently returned connection first.")


# --8<-- [start:database-config-docstring]
def build_database_config(settings: DatabaseSettings) -> SQLAlchemyAsyncConfig | None:
    """Build database configuration without opening a connection.

    Args:
        settings (DatabaseSettings): Profile, connection URL or fields, and engine pool options.

    Returns:
        SQLAlchemyAsyncConfig | None: Async PostgreSQL configuration, or None for the memory
            profile or when no PostgreSQL profile or connection details were supplied.

    Raises:
        ValueError: The selected database URL cannot be parsed or names an unsupported driver.
    """
    # --8<-- [end:database-config-docstring]
    if settings.profile == "memory":
        return None
    if settings.url is not None:
        url = _asyncpg_url(settings.url)
    elif settings.uses_connection_fields:
        from sqlalchemy.engine import URL

        url = URL.create(
            "postgresql+asyncpg",
            username=settings.user,
            password=settings.password,
            host=settings.host,
            port=settings.port,
            database=settings.database,
        )
    else:
        return None

    from advanced_alchemy.extensions.litestar import (
        AlembicAsyncConfig,
        AsyncSessionConfig,
        EngineConfig,
        SQLAlchemyAsyncConfig,
    )
    from litestar.serialization import decode_json

    return SQLAlchemyAsyncConfig(
        connection_string=url.render_as_string(hide_password=False),
        # The server's Problem Details plugin handles repository errors.
        set_default_exception_handler=False,
        before_send_handler="autocommit",
        session_config=AsyncSessionConfig(expire_on_commit=False),
        alembic_config=AlembicAsyncConfig(
            script_config="",
            script_location=str(MIGRATIONS_DIR),
            version_table_name=f"{APP_NAME}_db_version",
        ),
        engine_config=EngineConfig(
            hide_parameters=True,
            echo=settings.echo,
            echo_pool=settings.echo_pool,
            pool_size=settings.pool_size,
            max_overflow=settings.max_overflow,
            pool_timeout=settings.pool_timeout,
            pool_recycle=settings.pool_recycle,
            pool_pre_ping=settings.pool_pre_ping,
            pool_use_lifo=settings.pool_use_lifo,
            json_serializer=_encode_json,
            json_deserializer=decode_json,
        ),
    )


def _asyncpg_url(value: str) -> URL:
    """Normalize a PostgreSQL connection URL to the asyncpg driver.

    Args:
        value (str): Connection URL using postgres, postgresql, or postgresql+asyncpg.

    Returns:
        URL: Parsed connection URL with the asyncpg driver selected.

    Raises:
        ValueError: The input cannot be parsed or names an unsupported driver.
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

    return url.set(drivername="postgresql+asyncpg")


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
