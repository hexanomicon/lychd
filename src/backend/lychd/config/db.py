"""Validate PostgreSQL settings and build the optional async SQLAlchemy configuration."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, cast

from pydantic import BaseModel, ConfigDict, Field, model_validator

from lychd.config.constants import APP_NAME
from lychd.config.secret_files import SECRETS_DIR, read_secret_file

if TYPE_CHECKING:
    from advanced_alchemy.extensions.litestar import SQLAlchemyAsyncConfig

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
            "Administrator role that a new PostgreSQL database starts with. Vessel's container connects "
            "as a role with fewer rights, which lychd bind sets."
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
            "Name of the secret that holds the password of the role in user. Vessel reads it from a file of "
            "that name under /run/secrets, and nowhere else. lychd bind hands the administrator's password "
            "only to the job that creates the database."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def refuse_credentials(cls, data: object) -> object:
        """Refuse a password or URL in the settings, with the place to put the password instead.

        Args:
            data (object): Raw settings before validation.

        Returns:
            object: The same data when it carries no credential.

        Raises:
            ValueError: A password or a connection URL was supplied.
        """
        # Narrowing a copy keeps the type of data, which is returned unchanged.
        candidate: object = data
        given = cast("dict[str, object]", candidate) if isinstance(candidate, dict) else {}
        for name in ("password", "url"):
            if name in given:
                message = (
                    f"server.database.{name} is not accepted, because a database credential never comes from "
                    "settings, the environment or a URL. Put the password in a secret file and name the "
                    "file in server.database.password_secret."
                )
                raise ValueError(message)
        return data

    @property
    def uses_connection_fields(self) -> bool:
        """Whether PostgreSQL is enabled and reached through host, port, user, database and a password file.

        Returns:
            bool: False for the memory profile or when nothing enables PostgreSQL.
        """
        if self.profile == "memory":
            return False
        # Explicit connection settings opt into PostgreSQL even when the profile is omitted.
        return self.profile == "postgres" or bool(
            self.model_fields_set.intersection({"host", "port", "user", "database", "password_secret"})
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
def build_database_config(settings: DatabaseSettings, secrets_dir: Path = SECRETS_DIR) -> SQLAlchemyAsyncConfig | None:
    """Build database configuration without opening a connection.

    The password comes from the secret file named by password_secret and from nowhere else.

    Args:
        settings (DatabaseSettings): Profile, connection fields, the password file name and engine pool options.
        secrets_dir (Path): Folder that holds the mounted secret files.

    Returns:
        SQLAlchemyAsyncConfig | None: Async PostgreSQL configuration, or None for the memory
            profile or when no PostgreSQL profile or connection details were supplied.

    Raises:
        SecretFileError: PostgreSQL is enabled and the password file is missing or unusable.
    """
    # --8<-- [end:database-config-docstring]
    if not settings.uses_connection_fields:
        return None
    from sqlalchemy.engine import URL

    url = URL.create(
        "postgresql+asyncpg",
        username=settings.user,
        password=read_secret_file(settings.password_secret, secrets_dir),
        host=settings.host,
        port=settings.port,
        database=settings.database,
    )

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
