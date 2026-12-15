"""Register the Nexus Paths settings and directory picker routes."""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated

from litestar import get
from litestar.exceptions import NotFoundException, PermissionDeniedException, ValidationException
from litestar.params import QueryParameter

from lychd.domain.altar.nexus.sandbox.paths.schemas import PathsView
from lychd.domain.altar.nexus.security import NEXUS_OPERATOR_SCHEME, require_bearer
from lychd.system.browse import FolderListing, list_folder

if TYPE_CHECKING:
    from litestar.handlers import HTTPRouteHandler
    from pydantic import SecretStr

    from lychd.config.components.sandbox import MountSettings


def build_paths_routes(settings: MountSettings, token: SecretStr | None) -> tuple[HTTPRouteHandler, ...]:
    """Register read-only operator views using the current application settings.

    Args:
        settings (MountSettings): Startup configuration containing the source paths.
        token (SecretStr | None): Operator credential for both operations, or None to disable them.

    Returns:
        tuple[HTTPRouteHandler, ...]: Paths overview and directory picker.
    """
    guard = require_bearer(token)

    @get(
        "/nexus/sandbox/paths",
        operation_id="getNexusSandboxPaths",
        guards=[guard],
        security=[{NEXUS_OPERATOR_SCHEME: []}],
        response_headers={"Cache-Control": "no-store"},
        opt={"exclude_http_body_logging": True},
    )
    async def paths() -> PathsView:
        """Show the configured library and workspace roots.

        Returns:
            PathsView: Paths from the active application settings.
        """
        return PathsView(tuple(map(str, settings.library_sources)), tuple(map(str, settings.work_sources)))

    @get(
        "/nexus/sandbox/paths/browse",
        operation_id="browseNexusSandboxPaths",
        guards=[guard],
        security=[{NEXUS_OPERATOR_SCHEME: []}],
        response_headers={"Cache-Control": "no-store"},
        opt={"exclude_http_body_logging": True},
        sync_to_thread=True,
    )
    def browse(
        path: Annotated[str, QueryParameter(description="Absolute or home-relative directory on the server.")] = "~",
        *,
        hidden: Annotated[bool, QueryParameter(description="Include names that begin with a dot.")] = False,
    ) -> FolderListing:
        """List visible directory entries for the authorized operator.

        Args:
            path (str): Absolute directory or home-relative path on the server.
            hidden (bool): Include entries whose names start with a dot.

        Returns:
            FolderListing: Directory metadata without file contents.

        Raises:
            ValidationException: The submitted path has an invalid form or ends at a file.
            NotFoundException: The directory does not exist.
            PermissionDeniedException: The server cannot read the directory with its permissions.
        """
        try:
            return list_folder(path, show_hidden=hidden)
        except (ValueError, NotADirectoryError):
            raise ValidationException(
                detail="Choose an absolute directory or a path under the home directory."
            ) from None
        except FileNotFoundError:
            raise NotFoundException from None
        except PermissionError:
            raise PermissionDeniedException from None

    return paths, browse
