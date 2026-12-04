"""Run Alembic migrations with the engine and metadata supplied by Advanced Alchemy."""

import asyncio
from typing import cast

from advanced_alchemy.alembic.commands import AlembicCommandConfig
from advanced_alchemy.base import metadata_registry
from alembic import context
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import AsyncEngine

config = cast("AlembicCommandConfig", context.config)


def run_migrations(connection: Connection | None = None) -> None:
    """Run revisions against an open connection or write SQL in offline mode.

    Args:
        connection: Active connection supplied by the async engine for online migrations.
    """
    context.configure(
        connection=connection,
        url=config.db_url if connection is None else None,
        literal_binds=connection is None,
        target_metadata=metadata_registry.get(config.bind_key),
        compare_type=config.compare_type,
        version_table=config.version_table_name,
        version_table_pk=config.version_table_pk,
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Open and dispose the migration engine for an online run."""
    engine = cast("AsyncEngine", config.engine)
    try:
        async with engine.connect() as connection:
            await connection.run_sync(run_migrations)
    finally:
        await engine.dispose()


if context.is_offline_mode():
    run_migrations()
else:
    asyncio.run(run_migrations_online())
