"""Build the token-protected Nexus file preview route from this instance's operator grants."""

from __future__ import annotations

from contextlib import suppress
from dataclasses import dataclass
from functools import lru_cache
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, TypedDict

from litestar import get
from litestar.exceptions import (
    HTTPException,
    NotFoundException,
    PermissionDeniedException,
)
from litestar.exceptions.http_exceptions import RequestEntityTooLarge
from litestar.openapi.datastructures import ResponseSpec
from litestar.params import QueryParameter

from lychd.domain.altar.nexus.security import NEXUS_SECURITY_SCHEME, require_bearer
from lychd.system.file_preview import read_preview

if TYPE_CHECKING:
    from collections.abc import Callable

    from litestar.handlers import HTTPRouteHandler

    from lychd.config.server import WebSettings
    from lychd.config.settings import LoadedSettings


@dataclass(frozen=True)
class FilePreview:
    """UTF-8 contents of one authorized regular file, up to 64 KiB."""

    text: str


class FilePreviewProblem(TypedDict):
    """Public fields returned by the application's Problem Details handler."""

    status: int
    title: str
    detail: str


def build_nexus_file_route(current: Callable[[], LoadedSettings], web: WebSettings) -> HTTPRouteHandler:
    """Build the Nexus read operation with this application's approved roots and token.

    Args:
        current (Callable[[], LoadedSettings]): Returns the operator's shared paths in force.
        web (WebSettings): Operator credential scoped to the file preview.

    Returns:
        HTTPRouteHandler: A route that denies access until the operator configures both grants.
    """

    @lru_cache(maxsize=1)
    def pin_roots(loaded: LoadedSettings) -> dict[Path, Path]:
        """Keep configured aliases usable while pinning their permitted targets until the settings change.

        Args:
            loaded (LoadedSettings): One reading of the settings.

        Returns:
            dict[Path, Path]: Each shared path that exists, with links resolved.
        """
        roots: dict[Path, Path] = {}
        for root in (*loaded.lychd.library_sources, *loaded.lychd.work_sources):
            # Windows accepts /srv in the settings, but it names no drive there.
            if root.is_absolute():
                with suppress(OSError):
                    roots[root] = root.resolve(strict=True)
        return roots

    pin_roots(current())

    @get(
        "/nexus/files",
        operation_id="readNexusFile",
        guards=[require_bearer(web.nexus_read_token)],
        security=[{NEXUS_SECURITY_SCHEME: []}],
        sync_to_thread=True,
        opt={"exclude_http_body_logging": True},
        response_headers={"Cache-Control": "no-store"},
        description="Read a complete UTF-8 file under a configured workspace root. Files over 64 KiB return 413; other encodings return 415.",
        responses={
            status: ResponseSpec(FilePreviewProblem, media_type="application/problem+json", description=status.phrase)
            for status in (
                HTTPStatus.BAD_REQUEST,
                HTTPStatus.UNAUTHORIZED,
                HTTPStatus.FORBIDDEN,
                HTTPStatus.NOT_FOUND,
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
            )
        },
    )
    def read_file(
        path: Annotated[str, QueryParameter(description="Absolute file path under an approved root.")],
    ) -> FilePreview:
        """Read a file for the operator's Altar preview.

        Args:
            path (str): Absolute path of a shared file, or of a file in a shared directory.

        Returns:
            FilePreview: Complete file contents as a JSON text field.

        Raises:
            NotFoundException: The file is missing inside an approved root.
            PermissionDeniedException: The path is not a readable, permitted regular file.
            RequestEntityTooLarge: More than 64 KiB would be returned.
            HTTPException: The file is not valid UTF-8.
        """
        try:
            return FilePreview(text=read_preview(Path(path), pin_roots(current())))
        except (FileNotFoundError, NotADirectoryError):
            raise NotFoundException from None
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=HTTPStatus.UNSUPPORTED_MEDIA_TYPE, detail="A preview requires UTF-8 text."
            ) from None
        except OverflowError:
            raise RequestEntityTooLarge(detail="The file exceeds the 64 KiB preview limit.") from None
        except (OSError, ValueError):
            raise PermissionDeniedException from None

    return read_file
