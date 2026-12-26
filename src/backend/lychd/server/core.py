"""Use AppInit to register HTTP components and CLI commands with Litestar."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from click import Group
    from litestar.config.app import AppConfig

    from lychd.config.execution import ExecutionSettings
    from lychd.config.server import ServerSettings
    from lychd.config.settings import LychdSettings


async def health() -> dict[str, str]:
    """Report that the HTTP process is serving requests.

    Returns:
        dict[str, str]: The liveness response with status set to `ok`.
    """
    return {"status": "ok"}


class AppInit:
    """Register Litestar server components and application CLI commands."""

    def __init__(
        self,
        settings: ServerSettings,
        *,
        paths: LychdSettings | None = None,
        execution: ExecutionSettings | None = None,
    ) -> None:
        """Store the settings for this application instance.

        Args:
            settings (ServerSettings): Database, logging, and web settings for Litestar.
            paths (LychdSettings | None): Operator-approved source directories. Omission grants no file access.
            execution (ExecutionSettings | None): Active execution settings. Omission disables commands.
        """
        self.settings = settings
        self.paths = paths
        self.execution = execution

    def on_app_init(self, app_config: AppConfig) -> AppConfig:
        """Install the server plugins, middleware, health check, and Nexus file preview.

        Register SQLAlchemy and the job queue when the server settings enable PostgreSQL.

        Args:
            app_config (AppConfig): Litestar configuration to update in place.

        Returns:
            AppConfig: The same configuration object after initialization.

        Raises:
            SecretFileError: PostgreSQL is enabled and its password file is missing or unusable.
        """
        from litestar import get
        from litestar.openapi.config import OpenAPIConfig
        from litestar.openapi.spec import Components

        from lychd.__about__ import __version__
        from lychd.config.components import build_cors_config, build_csrf_config
        from lychd.config.execution import ExecutionSettings
        from lychd.config.settings import LychdSettings
        from lychd.domain.altar.nexus.files import build_nexus_file_route
        from lychd.domain.altar.nexus.sandbox.execution.controllers import build_execution_route
        from lychd.domain.altar.nexus.sandbox.paths.controllers import build_paths_routes
        from lychd.domain.altar.nexus.security import NEXUS_SCHEMES
        from lychd.server.plugins import build_plugins
        from lychd.server.readiness import build_ready_route
        from lychd.server.startup import verify_database_on_startup

        # Application metadata and OpenAPI
        settings = self.settings
        app_config.debug = settings.web.debug
        app_config.openapi_config = OpenAPIConfig(
            title=settings.web.name,
            version=__version__,
            use_handler_docstrings=True,
            components=Components(security_schemes={**NEXUS_SCHEMES}),
        )

        app_config.plugins.extend(build_plugins(settings))
        database_enabled = settings.database.uses_connection_fields
        if database_enabled:
            # An ordinary start never migrates, so a schema this release cannot use must stop it here.
            app_config.on_startup.append(verify_database_on_startup)

        # HTTP middleware
        app_config.cors_config = build_cors_config(settings.web)
        app_config.csrf_config = build_csrf_config(settings.web)

        # Routes. Each application owns its route handlers.
        paths = self.paths or LychdSettings()
        operator_token = settings.web.nexus_operator_token
        app_config.route_handlers.extend(
            (
                get("/health", operation_id="health", description="Check whether Vessel is serving HTTP.", security=[])(
                    health
                ),
                build_ready_route(database=database_enabled),
                build_nexus_file_route(paths, settings.web),
                *build_paths_routes(paths, operator_token),
                build_execution_route(self.execution or ExecutionSettings(), operator_token),
            )
        )

        # Dependencies and signature types for route injection belong here.
        # Lifespan hooks handle startup and shutdown. Event listeners register here as needed.
        return app_config

    def on_cli_init(self, cli: Group) -> None:
        """Register the shared LychD commands on Litestar's CLI.

        Args:
            cli (Group): Litestar command group for operator and worker commands.
        """
        from lychd.cli.commands import COMMANDS
        from lychd.cli.worker import worker_probe

        for command in COMMANDS:
            cli.add_command(command)
        cli.add_command(worker_probe)
