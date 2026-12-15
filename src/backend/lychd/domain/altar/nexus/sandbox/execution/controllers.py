"""Register the Nexus Execution view without launching any commands."""

from __future__ import annotations

from typing import TYPE_CHECKING

from litestar import get

from lychd.config.components.sandbox import COMMAND_CATALOG
from lychd.domain.altar.nexus.sandbox.execution.schemas import CommandView, ExecutionView
from lychd.domain.altar.nexus.security import NEXUS_OPERATOR_SCHEME, require_bearer
from lychd.system.processes import native_process_supported, resolve_system_executable

if TYPE_CHECKING:
    from litestar.handlers import HTTPRouteHandler
    from pydantic import SecretStr

    from lychd.config.components.sandbox import ExecutionSettings


def build_execution_route(settings: ExecutionSettings, token: SecretStr | None) -> HTTPRouteHandler:
    """Report the execution configuration and support detected on the server.

    Args:
        settings (ExecutionSettings): The application's execution profile.
        token (SecretStr | None): Operator credential, or None to disable the operation.

    Returns:
        HTTPRouteHandler: The read-only Execution settings route.
    """

    @get(
        "/nexus/sandbox/execution",
        operation_id="getNexusSandboxExecution",
        guards=[require_bearer(token)],
        security=[{NEXUS_OPERATOR_SCHEME: []}],
        response_headers={"Cache-Control": "no-store"},
        opt={"exclude_http_body_logging": True},
        sync_to_thread=True,
    )
    def execution() -> ExecutionView:
        """Show configured execution settings and the local command catalog.

        Returns:
            ExecutionView: Configured mode, limits and confinement, with the detected launcher status.
        """
        supported = settings.mode == "native" and settings.sandbox == "none" and native_process_supported()
        return ExecutionView(
            mode=settings.mode,
            sandbox=settings.sandbox,
            launcher="unverified" if supported else "unavailable",
            timeout_seconds=settings.timeout_seconds,
            max_output_bytes=settings.max_output_bytes,
            commands=tuple(
                CommandView(
                    name,
                    description,
                    allowed=name in settings.allowed_commands,
                    available=supported and resolve_system_executable(name) is not None,
                )
                for name, description in COMMAND_CATALOG.items()
            ),
        )

    return execution
