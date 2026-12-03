from typing import override

from advanced_alchemy.extensions.litestar import SQLAlchemyPlugin
from click import Group
from litestar import Litestar, get
from litestar.config.app import AppConfig
from litestar.config.response_cache import ResponseCacheConfig
from litestar.openapi.config import OpenAPIConfig
from litestar.plugins import CLIPluginProtocol, InitPluginProtocol
from litestar.plugins.problem_details import ProblemDetailsConfig, ProblemDetailsPlugin
from litestar.plugins.structlog import StructlogPlugin
from litestar.stores.memory import MemoryStore
from litestar.stores.registry import StoreRegistry
from litestar_granian import GranianPlugin

from lychd.__about__ import __version__
from lychd.cli.commands import show_help
from lychd.config.components import build_cors_config, build_csrf_config, build_structlog_config
from lychd.config.constants import CACHE_EXPIRATION
from lychd.config.db import build_database_config
from lychd.config.server import ServerSettings
from lychd.config.settings import get_settings


@get("/health")
async def health() -> dict[str, str]:
    """Report that the HTTP process is serving requests."""
    return {"status": "ok"}


class AppInit(InitPluginProtocol, CLIPluginProtocol):
    """Register Litestar server components and application CLI commands."""

    def __init__(self, settings: ServerSettings) -> None:
        """Keep the settings for this app factory invocation."""
        self.settings = settings

    @override
    def on_app_init(self, app_config: AppConfig) -> AppConfig:
        settings = self.settings
        app_config.debug = settings.web.debug
        app_config.openapi_config = OpenAPIConfig(
            title=settings.web.name,
            version=__version__,
            use_handler_docstrings=True,
        )

        app_config.plugins.append(GranianPlugin())
        database_config = build_database_config(settings.database)
        if database_config is not None:
            app_config.plugins.append(SQLAlchemyPlugin(config=database_config))
        app_config.plugins.extend(
            [
                StructlogPlugin(config=build_structlog_config(settings.logging)),
                ProblemDetailsPlugin(config=ProblemDetailsConfig(enable_for_all_http_exceptions=True)),
            ]
        )

        app_config.cors_config = build_cors_config(settings.web)
        app_config.csrf_config = build_csrf_config(settings.web)
        app_config.stores = StoreRegistry(default_factory=lambda _: MemoryStore())
        app_config.response_cache_config = ResponseCacheConfig(default_expiration=CACHE_EXPIRATION)

        # Routes and controllers
        app_config.route_handlers.append(health)

        # Register providers in app_config.dependencies and handler types in app_config.signature_namespace.

        # Register event subscribers in app_config.listeners.

        # Register startup and cleanup pairs in app_config.lifespan.
        return app_config

    @override
    def on_cli_init(self, cli: Group) -> None:
        cli.command("help")(show_help)


def create_app() -> Litestar:
    return Litestar(plugins=[AppInit(get_settings().server)])
