"""Register the Nexus Paths settings and directory picker routes."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Annotated

from litestar import get
from litestar.exceptions import NotFoundException, PermissionDeniedException, ValidationException
from litestar.params import QueryParameter

from lychd.config.settings import codex_mode
from lychd.domain.altar.nexus.sandbox.paths.schemas import PathsSnapshot
from lychd.domain.altar.nexus.sandbox.paths.snapshot import build_snapshot
from lychd.domain.altar.nexus.security import NEXUS_OPERATOR_SCHEME, require_bearer
from lychd.system.browse import FolderListing, list_folder
from lychd.system.paths import get_paths

if TYPE_CHECKING:
    from litestar.handlers import HTTPRouteHandler
    from pydantic import SecretStr

    from lychd.config.settings import LychdSettings


def build_paths_routes(settings: LychdSettings, token: SecretStr | None) -> tuple[HTTPRouteHandler, ...]:
    """Register read-only operator views using the current application settings.

    Args:
        settings (LychdSettings): Startup configuration containing the source paths.
        token (SecretStr | None): Operator credential for both operations, or None to disable them.

    Returns:
        tuple[HTTPRouteHandler, ...]: Paths overview and directory picker.
    """
    guard = require_bearer(token)
    loaded_at = datetime.now(UTC)

    @get(
        "/nexus/sandbox/paths",
        operation_id="getNexusSandboxPaths",
        guards=[guard],
        security=[{NEXUS_OPERATOR_SCHEME: []}],
        response_headers={"Cache-Control": "no-store"},
        opt={"exclude_http_body_logging": True},
        sync_to_thread=True,
    )
    def paths() -> PathsSnapshot:
        """Show the operator's shared paths and the ones that LychD keeps.

        Returns:
            PathsSnapshot: Every path rule from the settings loaded at startup.
        """
        return build_snapshot(settings, get_paths(), mode=codex_mode(), loaded_at=loaded_at)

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
