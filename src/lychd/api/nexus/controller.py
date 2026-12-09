"""Serve the Nexus Paths and Execution pages: what the agent may do, and sharing paths with it.

`GET /paths` and `GET /execution` describe the configuration in effect. `POST /paths` and
`DELETE /paths` share or unshare a folder or file by editing `lychd.toml`; `GET /browse` lists a
folder for the picker. The injected `Sandbox` is rebuilt from settings on every request, so a
grant applies to the next one.

Every route answers only requests addressed to this machine (`local_host_only`). Expected failures,
such as a missing path, return a `MessageView` with a 4xx status instead of raising: in debug mode
Litestar logs every exception that reaches its middleware with a traceback.
"""

from pathlib import Path

from litestar import Controller, Response, delete, get, post
from litestar.di import NamedDependency
from litestar.params import FromQuery
from litestar.status_codes import (
    HTTP_200_OK,
    HTTP_201_CREATED,
    HTTP_204_NO_CONTENT,
    HTTP_400_BAD_REQUEST,
    HTTP_403_FORBIDDEN,
    HTTP_404_NOT_FOUND,
    HTTP_409_CONFLICT,
)

from lychd.api.guards import local_host_only
from lychd.api.nexus.schemas import BrowseView, ExecutionView, GrantRequest, GrantResult, MessageView, PathsView
from lychd.config.settings_file import SettingsFileError
from lychd.domain.sandbox.errors import GrantOverriddenError, GrantRefusedError
from lychd.domain.sandbox.grants import grant, revoke
from lychd.domain.sandbox.service import Sandbox
from lychd.system.browse import list_folder

_MODE_NAMES = {"ro": "read-only", "rw": "read-write"}


def _failure(error: Exception) -> Response[MessageView]:
    """Turn an expected failure into a response the page can show.

    Args:
        error: A refused grant, a broken `lychd.toml`, or a folder that cannot be listed.

    Returns:
        The error message with 409 for an environment override or a broken `lychd.toml`, 404 for a
        missing path, 403 for an unreadable folder, and 400 otherwise.
    """
    match error:
        case GrantOverriddenError() | SettingsFileError():
            status = HTTP_409_CONFLICT
        case FileNotFoundError():
            status = HTTP_404_NOT_FOUND
        case PermissionError():
            status = HTTP_403_FORBIDDEN
        case _:
            status = HTTP_400_BAD_REQUEST
    return Response(MessageView(str(error)), status_code=status)


class NexusController(Controller):
    """Endpoints for the Nexus Paths and Execution pages."""

    path = "/api/nexus"
    tags = ["Nexus"]  # noqa: RUF012 - Litestar reads this class attribute as declared.
    guards = [local_host_only]  # noqa: RUF012 - Litestar reads this class attribute as declared.

    @get("/paths", sync_to_thread=False)
    def paths(self, sandbox: NamedDependency[Sandbox]) -> PathsView:
        """List the folders and files the agent may read and write.

        Args:
            sandbox: The sandbox for the current settings, injected by Litestar.

        Returns:
            Read-only and read-write entries with their source, the folders closed to the agent,
            and the LychD settings paths it may read but never write.
        """
        return PathsView.from_policy(sandbox.policy)

    @post("/paths", sync_to_thread=False)
    def share(
        self, data: GrantRequest, sandbox: NamedDependency[Sandbox], config_file: NamedDependency[Path]
    ) -> Response[GrantResult] | Response[MessageView]:
        """Share a folder or file with the agent, saved to `lychd.toml`.

        Args:
            data: The path and whether to share it read-only or read-write.
            sandbox: The sandbox for the current settings, for the folders LychD keeps closed.
            config_file: The settings file to edit.

        Returns:
            HTTP 201 with the stored entry, or a `MessageView` saying why it was refused.
        """
        try:
            entry = grant(config_file, sandbox.policy, data.path, data.mode)
        except (GrantRefusedError, SettingsFileError) as error:
            return _failure(error)
        message = f"Shared {_MODE_NAMES[data.mode]}: {entry}"
        return Response(GrantResult(entry, data.mode, message), status_code=HTTP_201_CREATED)

    # Declared 200 because Litestar refuses a 204 route whose return type has a body; success
    # returns an explicit empty 204 response.
    @delete("/paths", status_code=HTTP_200_OK, sync_to_thread=False)
    def unshare(
        self, path: FromQuery[str], config_file: NamedDependency[Path]
    ) -> Response[MessageView] | Response[None]:
        """Stop sharing a folder or file that was added on this page or in `lychd.toml`.

        Args:
            path: The entry to remove, as a query parameter.
            config_file: The settings file to edit.

        Returns:
            Nothing (HTTP 204) when removed; HTTP 404 if it was not an added entry; or a
            `MessageView` saying why it was refused.
        """
        try:
            removed = revoke(config_file, path)
        except (GrantRefusedError, SettingsFileError) as error:
            return _failure(error)
        if not removed:
            message = f"{path} was not added in lychd.toml; LychD's own folders cannot be removed"
            return Response(MessageView(message), status_code=HTTP_404_NOT_FOUND)
        return Response(None, status_code=HTTP_204_NO_CONTENT)

    @get("/browse", sync_to_thread=False)
    def browse(
        self,
        path: FromQuery[str] = "~",
        hidden: FromQuery[bool] = False,  # noqa: FBT002 - query parameter
    ) -> Response[BrowseView] | Response[MessageView]:
        """List a folder for the picker on the Paths page.

        Args:
            path: The folder to list, absolute or starting with `~`.
            hidden: Include names starting with a dot.

        Returns:
            The folder's items, folders first, or a `MessageView` if it cannot be listed.
        """
        try:
            listing = list_folder(path, show_hidden=hidden)
        except OSError as error:
            return _failure(error)
        return Response(BrowseView.from_listing(listing))

    @get("/execution", sync_to_thread=False)
    def execution(self, sandbox: NamedDependency[Sandbox]) -> ExecutionView:
        """Describe how the agent runs commands, and list the whole command catalog.

        Args:
            sandbox: The sandbox for the current settings, injected by Litestar.

        Returns:
            Mode, sandbox, limits and every catalog command with whether it is switched on.
        """
        return ExecutionView.from_settings(sandbox.execution)
