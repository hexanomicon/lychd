"""Build the Litestar application from server settings with create_app."""

from typing import override

from advanced_alchemy.extensions.litestar import SQLAlchemyPlugin
from click import Group
from litestar import Litestar, get
from litestar.config.app import AppConfig
from litestar.di import Provide
from litestar.openapi.config import OpenAPIConfig
from litestar.plugins import CLIPluginProtocol, InitPluginProtocol
from litestar.plugins.problem_details import ProblemDetailsConfig, ProblemDetailsPlugin
from litestar.plugins.structlog import StructlogPlugin
from litestar.stores.memory import MemoryStore
from litestar.stores.registry import StoreRegistry
from litestar_granian import GranianPlugin

from lychd.__about__ import __version__
from lychd.api.dependencies import provide_config_file, provide_sandbox
from lychd.api.dev import SandboxPlaygroundController, nexus_dev_page
from lychd.api.nexus import NexusController
from lychd.cli.commands import config_path, show_help
from lychd.config.components import build_cors_config, build_csrf_config, build_structlog_config
from lychd.config.db import build_database_config
from lychd.config.server import ServerSettings
from lychd.config.settings import get_settings


@get("/health")
async def health() -> dict[str, str]:
    """Report that the HTTP process is serving requests.

    Returns:
        The liveness response with status set to `ok`.
    """
    return {"status": "ok"}


class AppInit(InitPluginProtocol, CLIPluginProtocol):
    """Register Litestar server components and application CLI commands."""

    def __init__(self, settings: ServerSettings) -> None:
        """Store the settings for this application instance.

        Args:
            settings: Validated server settings used to configure Litestar.
        """
        self.settings = settings

    @override
    def on_app_init(self, app_config: AppConfig) -> AppConfig:
        """Install the server plugins, middleware settings, and health route.

        Args:
            app_config: Litestar configuration to update in place.

        Returns:
            The updated configuration.

        Raises:
            ValueError: The database URL is invalid or uses an unsupported driver.
        """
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

        app_config.dependencies["sandbox"] = Provide(provide_sandbox, sync_to_thread=False)
        app_config.dependencies["config_file"] = Provide(provide_config_file, sync_to_thread=False)
        app_config.route_handlers.extend([health, NexusController])

        if settings.web.debug:  # Development only: a test page and endpoints that run the sandbox guards over HTTP.
            app_config.route_handlers.extend([nexus_dev_page, SandboxPlaygroundController])
        return app_config

    @override
    def on_cli_init(self, cli: Group) -> None:
        """Register the shared LychD commands on Litestar's CLI.

        Args:
            cli: Click group to extend.
        """
        cli.add_command(config_path)
        cli.add_command(show_help)


def create_app() -> Litestar:
    """Load server settings and initialize the HTTP application.

    Returns:
        The configured Litestar ASGI application.
    """
    return Litestar(plugins=[AppInit(get_settings().server)])
