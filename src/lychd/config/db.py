from typing import Any, Literal

from advanced_alchemy.extensions.litestar import AsyncSessionConfig, EngineConfig, SQLAlchemyAsyncConfig
from litestar.serialization import decode_json, encode_json
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


class DatabaseSettings(BaseModel):
    """PostgreSQL connection and pool settings from [server.database]."""

    model_config = ConfigDict(hide_input_in_errors=True)

    profile: Literal["memory", "postgres"] | None = None
    url: str | None = Field(default=None, repr=False)
    host: str = Field(default="localhost", min_length=1)
    port: int = Field(default=5432, ge=1, le=65535)
    user: str = Field(default="lich", min_length=1)
    database: str = Field(default="lychd", min_length=1)
    image: str = "docker.io/pgvector/pgvector:pg19"
    password_secret: str = "lychd_db_password"  # noqa: S105 - Podman secret name.
    password: str | None = Field(default=None, min_length=1, exclude=True, repr=False)

    echo: bool = False
    echo_pool: bool | Literal["debug"] = False
    pool_size: int = Field(default=5, ge=0)
    max_overflow: int = Field(default=10, ge=-1)
    pool_timeout: int = Field(default=30, ge=0)
    pool_recycle: int = Field(default=300, ge=-1)
    pool_pre_ping: bool = True
    pool_use_lifo: bool = True


def build_database_config(settings: DatabaseSettings) -> SQLAlchemyAsyncConfig | None:
    if settings.profile == "memory":
        return None
    if settings.url is not None:
        url = _asyncpg_url(settings.url)
    elif (
        settings.profile == "postgres"
        or settings.password is not None
        or settings.model_fields_set.intersection({"host", "port", "user", "database"})
    ):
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

    return SQLAlchemyAsyncConfig(
        connection_string=url.render_as_string(hide_password=False),
        before_send_handler="autocommit",
        session_config=AsyncSessionConfig(expire_on_commit=False),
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
    # The asyncpg dialect expects text and adds the binary prefix for JSONB itself.
    return encode_json(value).decode("utf-8")
