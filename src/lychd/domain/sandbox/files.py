"""Read and write files for the agent: the `read_file` and `write_file` guards.

Reads are allowed in every shared folder, writes only in read-write ones. The final path component
is opened with `O_NOFOLLOW`, so a file swapped for a symlink after the check is refused.
"""

import os
from pathlib import Path
from typing import Final

from lychd.domain.sandbox.guard import check_access
from lychd.domain.sandbox.schemas import AccessPolicy, FileText

_NOFOLLOW: Final = getattr(os, "O_NOFOLLOW", 0)


def read_file(policy: AccessPolicy, path: Path | str, max_bytes: int, cwd: Path | None = None) -> FileText:
    """Read a text file inside a shared folder.

    Args:
        policy: The folders the agent may use.
        path: The file. Relative paths are taken from `cwd`.
        max_bytes: Read at most this many bytes.
        cwd: The folder for relative paths. Defaults to the workspace.

    Returns:
        The file's text, capped at `max_bytes`.

    Raises:
        AccessDeniedError: The file is outside the shared folders.
        IsADirectoryError: The path is a folder.
    """
    resolved = check_access(policy, path, "read", cwd or policy.workspace)
    if resolved.is_dir():
        raise IsADirectoryError(str(resolved))
    fd = os.open(resolved, os.O_RDONLY | _NOFOLLOW)
    with os.fdopen(fd, "rb") as file:
        data = file.read(max_bytes + 1)
    return FileText(resolved, data[:max_bytes].decode("utf-8", errors="replace"), len(data) > max_bytes)


def write_file(policy: AccessPolicy, path: Path | str, content: str, cwd: Path | None = None) -> Path:
    """Create or replace a text file inside a read-write folder.

    Missing parent folders are created; they are inside the same read-write folder.

    Args:
        policy: The folders the agent may use.
        path: The file. Relative paths are taken from `cwd`.
        content: The text to write, encoded as UTF-8.
        cwd: The folder for relative paths. Defaults to the workspace.

    Returns:
        The resolved path that was written.

    Raises:
        AccessDeniedError: The file is outside the read-write folders.
    """
    resolved = check_access(policy, path, "write", cwd or policy.workspace)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(resolved, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW, 0o644)
    with os.fdopen(fd, "wb") as file:
        file.write(content.encode())
    return resolved
