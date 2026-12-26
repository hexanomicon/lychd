"""Build the ordered Litestar plugins for one application instance."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from litestar.plugins import PluginProtocol

    from lychd.config.server import ServerSettings


def build_plugins(settings: ServerSettings) -> list[PluginProtocol]:
    """Create the server plugins, enabling SQLAlchemy and the job queue with PostgreSQL.

    Args:
        settings (ServerSettings): Database, jobs, logging, and web debug options for this application.

    Returns:
        list[PluginProtocol]: Fresh plugin instances in registration order.

    Raises:
        SecretFileError: PostgreSQL is enabled and its password file is missing or unusable.
    """
    from litestar.plugins.problem_details import ProblemDetailsPlugin
    from litestar.plugins.structlog import StructlogPlugin
    from litestar_granian import GranianPlugin

    from lychd.config.db import build_database_config
    from lychd.config.logging import build_structlog_config
    from lychd.lib.exceptions import build_problem_details_config

    plugins: list[PluginProtocol] = [GranianPlugin()]
    database_config = build_database_config(settings.database)
    if database_config is not None:
        from advanced_alchemy.extensions.litestar import SQLAlchemyPlugin
        from litestar_queues import QueuePlugin

        from lychd.config.jobs import build_queue_config

        plugins.append(SQLAlchemyPlugin(config=database_config))
        plugins.append(QueuePlugin(config=build_queue_config(settings.jobs, database_config)))
    plugins.extend(
        [
            StructlogPlugin(
                config=build_structlog_config(settings.logging, csrf_cookie_name=settings.web.csrf_cookie_name)
            ),
            ProblemDetailsPlugin(config=build_problem_details_config(debug=settings.web.debug)),
        ]
    )
    return plugins
