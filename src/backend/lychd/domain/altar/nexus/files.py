"""Build the token-protected Nexus file preview route from this instance's operator grants."""

from __future__ import annotations

from dataclasses import dataclass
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
    from litestar.handlers import HTTPRouteHandler

    from lychd.config.components.sandbox import MountSettings
    from lychd.config.components.web import WebSettings


@dataclass(frozen=True)
class FilePreview:
    """UTF-8 contents of one authorized regular file, up to 64 KiB."""

    text: str


class FilePreviewProblem(TypedDict):
    """Public fields returned by the application's Problem Details handler."""

    status: int
    title: str
    detail: str


def build_nexus_file_route(settings: MountSettings, web: WebSettings) -> HTTPRouteHandler:
    """Build the Nexus read operation with this application's approved roots and token.

    Args:
        settings (MountSettings): Host directories designated for read-only or read-write access.
        web (WebSettings): Operator credential scoped to the file preview.

    Returns:
        HTTPRouteHandler: A route that denies access until the operator configures both grants.
    """
    # Keep configured aliases usable while pinning their permitted targets at startup.
    roots = {
        root: root.resolve()
        for root in (*settings.library_sources, *settings.work_sources)
        if root.is_absolute() and root.is_dir()
    }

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
            path (str): Absolute path under a configured library or work directory.

        Returns:
            FilePreview: Complete file contents as a JSON text field.

        Raises:
            NotFoundException: The file is missing inside an approved root.
            PermissionDeniedException: The path is not a readable, permitted regular file.
            RequestEntityTooLarge: More than 64 KiB would be returned.
            HTTPException: The file is not valid UTF-8.
        """
        try:
            return FilePreview(text=read_preview(Path(path), roots))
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
