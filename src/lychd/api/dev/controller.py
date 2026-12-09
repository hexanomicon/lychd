"""Development-only page and endpoints for trying the sandbox guards by hand.

The agent calls the guards in process; nothing in production runs commands over HTTP. These routes
are registered only when `server.web.debug` is true (for example `SERVER__WEB__DEBUG=true`), so
the team can watch the folder and command rules allow or refuse real requests from a browser.

Every route goes through `_attempt`, which turns refusals into HTTP 403 and bad input into HTTP 400,
both with a `TryResult` body. Converting here rather than in Litestar exception handlers matters:
in debug mode Litestar logs every exception that reaches its middleware as an uncaught error with a
traceback, and a refusal is an expected answer, not an error.
"""

import shlex
from collections.abc import Callable
from pathlib import Path
from typing import Final

from litestar import Controller, MediaType, Response, get, post
from litestar.di import NamedDependency
from litestar.status_codes import HTTP_201_CREATED, HTTP_400_BAD_REQUEST, HTTP_403_FORBIDDEN

from lychd.api.dev.schemas import ReadRequest, RunRequest, TryResult, WriteRequest
from lychd.api.guards import local_host_only
from lychd.domain.sandbox.errors import SandboxDeniedError
from lychd.domain.sandbox.service import Sandbox

_PAGE: Final = Path(__file__).with_name("static") / "nexus_dev.html"


def _attempt(action: Callable[[], TryResult]) -> Response[TryResult]:
    """Run one guarded action and answer with its result, a refusal, or an input error.

    Args:
        action: Calls a sandbox operation and describes the result.

    Returns:
        HTTP 201 with the result; HTTP 403 with outcome `denied` if the sandbox refused; HTTP 400
        with outcome `error` for input it could not act on, such as an unclosed quote or a missing
        folder.
    """
    try:
        return Response(action(), status_code=HTTP_201_CREATED)
    except SandboxDeniedError as error:
        return Response(TryResult("denied", str(error)), status_code=HTTP_403_FORBIDDEN)
    except (OSError, ValueError) as error:
        return Response(TryResult("error", f"{type(error).__name__}: {error}"), status_code=HTTP_400_BAD_REQUEST)


@get("/dev/nexus", media_type=MediaType.HTML, sync_to_thread=False, include_in_schema=False)
def nexus_dev_page() -> str:
    """Serve the plain test page for Nexus Paths and Execution.

    Returns:
        The HTML page.
    """
    return _PAGE.read_text(encoding="utf-8")


class SandboxPlaygroundController(Controller):
    """Run the three guards from a browser. Registered only in debug mode."""

    path = "/api/dev/sandbox"
    tags = ["Development"]  # noqa: RUF012 - Litestar reads this class attribute as declared.
    guards = [local_host_only]  # noqa: RUF012 - Litestar reads this class attribute as declared.

    @post("/run", sync_to_thread=True)
    def run(self, data: RunRequest, sandbox: NamedDependency[Sandbox]) -> Response[TryResult]:
        """Split a command line like a shell would, then run it through the exec guard.

        Args:
            data: The command line and an optional working folder.
            sandbox: The sandbox for the current settings, injected by Litestar.

        Returns:
            The command's exit status and output, or why it was refused.
        """
        return _attempt(lambda: TryResult.from_command(sandbox.run(shlex.split(data.command), data.cwd or None)))

    @post("/read", sync_to_thread=False)
    def read(self, data: ReadRequest, sandbox: NamedDependency[Sandbox]) -> Response[TryResult]:
        """Read a file through the read_file guard.

        Args:
            data: The file path.
            sandbox: The sandbox for the current settings, injected by Litestar.

        Returns:
            The file's text, or why it was refused.
        """
        return _attempt(lambda: TryResult.from_file(sandbox.read_file(data.path)))

    @post("/write", sync_to_thread=False)
    def write(self, data: WriteRequest, sandbox: NamedDependency[Sandbox]) -> Response[TryResult]:
        """Write a file through the write_file guard.

        Args:
            data: The file path and text.
            sandbox: The sandbox for the current settings, injected by Litestar.

        Returns:
            Where the file was written, or why it was refused.
        """
        return _attempt(lambda: TryResult.from_written(sandbox.write_file(data.path, data.content)))
