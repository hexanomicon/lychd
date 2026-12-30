"""Register the Nexus Paths routes, which list, browse, share and stop sharing paths."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, Annotated, Final

from litestar import Router, delete, get, put
from litestar.exceptions import HTTPException, NotFoundException, PermissionDeniedException, ValidationException
from litestar.params import JSONBody, QueryParameter

from lychd.config.settings import CodexSaveError, codex_mode, update_sources
from lychd.domain.altar.nexus.sandbox.paths.schemas import PathsSnapshot, ShareRequest
from lychd.domain.altar.nexus.sandbox.paths.snapshot import build_own_policy, build_snapshot
from lychd.domain.altar.nexus.security import NEXUS_OPERATOR_SCHEME, require_bearer
from lychd.domain.sandbox.paths.grants import share_path, unshare_path
from lychd.domain.sandbox.paths.guard import AccessDeniedError
from lychd.system.browse import FolderListing, list_folder
from lychd.system.paths import get_paths

if TYPE_CHECKING:
    from collections.abc import Callable

    from pydantic import SecretStr

    from lychd.config.settings import LoadedSettings, LychdSettings

# A browser never adds the bearer token by itself, so another site cannot forge these requests.
_SAVE_OPTIONS: Final = {"exclude_http_body_logging": True, "exclude_from_csrf": True}


def build_paths_routes(current: Callable[[], LoadedSettings], token: SecretStr | None) -> Router:
    """Register the operations that Altar needs to show and change the shared paths.

    Args:
        current (Callable[[], LoadedSettings]): Returns the operator's shared paths in force.
        token (SecretStr | None): Operator credential for every operation, or None to disable them.

    Returns:
        Router: Paths overview, directory picker, sharing, and withdrawal.
    """
    guard = require_bearer(token)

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
            PathsSnapshot: Every path rule in force.
        """
        loaded = current()
        return build_snapshot(loaded.lychd, get_paths(), mode=codex_mode(), loaded_at=loaded.loaded_at)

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

    @put(
        "/nexus/sandbox/paths",
        operation_id="shareNexusSandboxPath",
        status_code=HTTPStatus.NO_CONTENT,
        guards=[guard],
        security=[{NEXUS_OPERATOR_SCHEME: []}],
        opt=_SAVE_OPTIONS,
        sync_to_thread=True,
    )
    def share(data: JSONBody[ShareRequest]) -> None:
        """Share a file or folder, or change the access of a shared one.

        Args:
            data (JSONBody[ShareRequest]): Path on the server, with the access to give.
        """
        _save(
            lambda settings: share_path(
                settings,
                data.path,
                "rw" if data.access == "read-write" else "ro",
                policy=build_own_policy(settings, get_paths()),
            )
        )

    @delete(
        "/nexus/sandbox/paths",
        operation_id="unshareNexusSandboxPath",
        guards=[guard],
        security=[{NEXUS_OPERATOR_SCHEME: []}],
        opt=_SAVE_OPTIONS,
        sync_to_thread=True,
    )
    def unshare(
        path: Annotated[str, QueryParameter(description="Absolute or home-relative path that is shared.")],
    ) -> None:
        """Stop sharing a path. It stays reachable if a folder above it is shared.

        Args:
            path (str): Shared path, which may no longer exist. A path that is not shared changes nothing.
        """
        _save(lambda settings: unshare_path(settings, path))

    # Litestar 2.25 breaks a handler with sync_to_thread when others join its path one by one. A router adds them together.
    return Router(path="/", route_handlers=[paths, browse, share, unshare])


def _save(change: Callable[[LychdSettings], LychdSettings]) -> None:
    """Save a change to the shared paths and answer a refusal with its reason.

    Args:
        change (Callable[[LychdSettings], LychdSettings]): Returns the wanted settings for the stored ones.

    Raises:
        ValidationException: The path is relative or names no file or folder.
        PermissionDeniedException: LychD protects the path, or Vessel cannot open it.
        HTTPException: The Codex cannot take the change (409).
    """
    try:
        update_sources(change)
    except CodexSaveError as error:
        raise HTTPException(status_code=HTTPStatus.CONFLICT, detail=str(error)) from error
    except AccessDeniedError as error:
        raise PermissionDeniedException(detail=str(error)) from None
    except OSError:
        raise PermissionDeniedException(detail="Vessel cannot open this path.") from None
    except ValueError as error:
        raise ValidationException(detail=str(error)) from None
