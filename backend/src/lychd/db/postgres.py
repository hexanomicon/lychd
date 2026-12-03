"""Postgres access: connection settings, the pgvector codec and the migration runner."""

from __future__ import annotations

import asyncio
from importlib import resources
from typing import Any

import asyncpg

from lychd.config import settings
from lychd.config.constants import DB_NAME, DB_USER, HOST
from lychd.system.services.credentials import pg_password


def connect_kwargs() -> dict[str, Any]:
    return {
        "host": HOST,
        "port": settings.ports().postgres,
        "user": DB_USER,
        "password": pg_password(settings.paths()),
        "database": DB_NAME,
    }


def dsn_for_display() -> str:
    k = connect_kwargs()
    return f"postgresql://{k['user']}:****@{k['host']}:{k['port']}/{k['database']}"


# pgvector's text format is "[0.1,0.2,...]". A text codec avoids depending on numpy.
def _encode_vector(v: list[float]) -> str:
    return "[" + ",".join(repr(float(x)) for x in v) + "]"


def _decode_vector(s: str) -> list[float]:
    return [float(x) for x in s.strip("[]").split(",")] if s != "[]" else []


async def _init_connection(conn: asyncpg.Connection) -> None:
    await conn.set_type_codec("vector", encoder=_encode_vector, decoder=_decode_vector, format="text")


async def connect_with_retry(timeout: float = 30) -> asyncpg.Connection:
    """Connect, retrying while the container's port forwarding settles."""
    deadline = asyncio.get_running_loop().time() + timeout
    while True:
        try:
            return await asyncpg.connect(**connect_kwargs(), timeout=5)
        except (OSError, asyncpg.CannotConnectNowError, asyncpg.ConnectionDoesNotExistError, asyncio.TimeoutError):
            if asyncio.get_running_loop().time() > deadline:
                raise
            await asyncio.sleep(0.5)


async def create_pool() -> asyncpg.Pool:
    return await asyncpg.create_pool(**connect_kwargs(), min_size=1, max_size=5, init=_init_connection)


def _migrations() -> list[tuple[str, str]]:
    folder = resources.files("lychd.db") / "migrations"
    files = sorted((f for f in folder.iterdir() if f.name.endswith(".sql")), key=lambda f: f.name)
    return [(f.name.removesuffix(".sql"), f.read_text()) for f in files]


async def migrate() -> list[str]:
    """Apply SQL migrations that haven't run yet, each in its own transaction."""
    conn = await connect_with_retry()
    try:
        await conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations ("
            " version text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        applied = {r["version"] for r in await conn.fetch("SELECT version FROM schema_migrations")}
        ran = []
        for version, sql in _migrations():
            if version in applied:
                continue
            async with conn.transaction():
                await conn.execute(sql)
                await conn.execute("INSERT INTO schema_migrations (version) VALUES ($1)", version)
            ran.append(version)
        return ran
    finally:
        await conn.close()
