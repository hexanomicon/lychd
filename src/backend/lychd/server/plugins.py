"""Build the ordered Litestar plugins for one application instance."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from litestar.plugins import PluginProtocol

    from lychd.config.components.server import ServerSettings


def build_plugins(settings: ServerSettings) -> list[PluginProtocol]:
    """Create the server plugins and configure PostgreSQL for SQLAlchemy and the job queue.

    Args:
        settings (ServerSettings): Database, jobs, logging, and web debug options for this application.

    Returns:
        list[PluginProtocol]: Fresh plugin instances in registration order.

    Raises:
        ValueError: PostgreSQL connection settings are missing or invalid.
    """
    from advanced_alchemy.extensions.litestar import SQLAlchemyPlugin
    from litestar.plugins.problem_details import ProblemDetailsPlugin
    from litestar.plugins.structlog import StructlogPlugin
    from litestar_granian import GranianPlugin
    from litestar_queues import QueuePlugin

    from lychd.config.components.db import build_database_config
    from lychd.config.components.jobs import build_queue_config
    from lychd.config.components.logging import build_structlog_config
    from lychd.lib.exceptions import build_problem_details_config

    database_config = build_database_config(settings.database)
    return [
        GranianPlugin(),
        SQLAlchemyPlugin(config=database_config),
        QueuePlugin(config=build_queue_config(settings.jobs, database_config)),
        StructlogPlugin(
            config=build_structlog_config(settings.logging, csrf_cookie_name=settings.web.csrf_cookie_name)
        ),
        ProblemDetailsPlugin(config=build_problem_details_config(debug=settings.web.debug)),
    ]
