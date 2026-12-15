"""Use AppInit to register HTTP components and CLI commands with Litestar."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from click import Group
    from litestar.config.app import AppConfig

    from lychd.config.components.sandbox import ExecutionSettings, MountSettings
    from lychd.config.components.server import ServerSettings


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
        paths: MountSettings | None = None,
        execution: ExecutionSettings | None = None,
    ) -> None:
        """Store the settings for this application instance.

        Args:
            settings (ServerSettings): Database, logging, and web settings for Litestar.
            paths (MountSettings | None): Operator-approved source directories. Omission grants no file access.
            execution (ExecutionSettings | None): Active execution settings. Omission disables commands.
        """
        self.settings = settings
        self.paths = paths
        self.execution = execution

    def on_app_init(self, app_config: AppConfig) -> AppConfig:
        """Install the server plugins, middleware, health check, and Nexus file preview.

        Register SQLAlchemy and the job queue for the configured PostgreSQL database.

        Args:
            app_config (AppConfig): Litestar configuration to update in place.

        Returns:
            AppConfig: The same configuration object after initialization.

        Raises:
            OSError: A configured service credential file cannot be read.
            ValueError: The PostgreSQL or service credential configuration is invalid.
        """
        from litestar import get
        from litestar.config.cors import CORSConfig
        from litestar.config.csrf import CSRFConfig
        from litestar.openapi.config import OpenAPIConfig
        from litestar.openapi.spec import Components

        from lychd.__about__ import __version__
        from lychd.config.components.sandbox import ExecutionSettings, MountSettings
        from lychd.domain.altar.nexus.files import build_nexus_file_route
        from lychd.domain.altar.nexus.sandbox.execution.controllers import build_execution_route
        from lychd.domain.altar.nexus.sandbox.paths.controllers import build_paths_routes
        from lychd.domain.altar.nexus.security import NEXUS_SCHEMES
        from lychd.server.plugins import build_plugins

        # Application metadata and OpenAPI
        settings = self.settings
        web = settings.web.resolve_credentials()
        app_config.debug = web.debug
        app_config.openapi_config = OpenAPIConfig(
            title=web.name,
            version=__version__,
            use_handler_docstrings=True,
            components=Components(security_schemes={**NEXUS_SCHEMES}),
        )

        app_config.plugins.extend(build_plugins(settings))

        # HTTP middleware
        app_config.cors_config = CORSConfig(allow_origins=web.allowed_cors_origins)
        secret_key = web.secret_key
        app_config.csrf_config = (
            CSRFConfig(
                secret=secret_key.get_secret_value(),
                cookie_name=web.csrf_cookie_name,
                cookie_secure=web.csrf_cookie_secure,
            )
            if secret_key is not None
            else None
        )

        # Routes. Each application owns its route handlers.
        paths = self.paths or MountSettings()
        operator_token = web.nexus_operator_token
        app_config.route_handlers.extend(
            (
                get("/health", operation_id="health", description="Check whether Vessel is serving HTTP.", security=[])(
                    health
                ),
                build_nexus_file_route(paths, web),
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
