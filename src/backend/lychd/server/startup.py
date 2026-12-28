"""Stop Vessel from starting when the database cannot serve this release."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from lychd.server.readiness import check_database

if TYPE_CHECKING:
    from litestar import Litestar
    from sqlalchemy.ext.asyncio import AsyncEngine


class StartupError(RuntimeError):
    """The database is unreachable or its schema does not match this release.

    The message says what is wrong and what to do. It never contains a credential.
    """


async def require_ready_schema(engine: AsyncEngine) -> None:
    """Check the database with the runtime role and refuse to continue when it is not ready.

    The check only reads. A normal start never migrates, and an old schema is not repaired here.

    Args:
        engine (AsyncEngine): Engine for the runtime role.

    Raises:
        StartupError: PostgreSQL did not answer, or the schema is not ready. The message lists every problem.
    """
    problems = [check.message for check in await check_database(engine) if not check.ok]
    if problems:
        raise StartupError(" ".join(problems))


async def verify_database_on_startup(app: Litestar) -> None:
    """Litestar startup hook: require a ready schema before HTTP serves its first request.

    Args:
        app (Litestar): Application whose SQLAlchemy plugin owns the runtime engine.
    """
    from advanced_alchemy.extensions.litestar import SQLAlchemyPlugin

    config = app.plugins.get(SQLAlchemyPlugin).config[0]
    await require_ready_schema(cast("AsyncEngine", config.get_engine()))
