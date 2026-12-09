"""Read and replace approved regular files using host directory descriptors.

Callers supply canonical absolute paths they have already authorized.
"""

import os
import secrets
import stat
from collections.abc import Generator
from contextlib import ExitStack, contextmanager, suppress
from pathlib import Path


@contextmanager
def _open_parent(path: Path) -> Generator[int]:
    """Walk to a canonical parent without following symlinks introduced during traversal.

    Args:
        path (Path): Canonical absolute path to a file.

    Yields:
        int: Open descriptor for the containing directory.

    Raises:
        OSError: Descriptor-relative traversal is unavailable or a parent cannot be opened.
        IsADirectoryError: The path is a filesystem root.
        ValueError: The path is not a canonical absolute path.
    """
    if not path.is_absolute() or ".." in path.parts:
        msg = "File access requires a canonical absolute path"
        raise ValueError(msg)
    if not path.name:
        raise IsADirectoryError(path)
    if os.open not in os.supports_dir_fd or not all(hasattr(os, flag) for flag in ("O_DIRECTORY", "O_NOFOLLOW")):
        msg = "The host cannot open files relative to a verified directory"
        raise OSError(msg)

    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        parent = os.open(path.anchor, flags)
        stack.callback(os.close, parent)
        for component in path.parts[1:-1]:
            parent = os.open(component, flags, dir_fd=parent)
            stack.callback(os.close, parent)
        yield parent


def _require_regular_file(info: os.stat_result, path: Path) -> None:
    """Reject non-regular files and file identities shared by multiple directory entries.

    Args:
        info (os.stat_result): Metadata from the file or its opened descriptor.
        path (Path): Path used in the error report.

    Raises:
        IsADirectoryError: The path is a directory.
        PermissionError: The path refers to a special file, a symlink, or a hard-linked file.
    """
    if stat.S_ISDIR(info.st_mode):
        raise IsADirectoryError(path)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        msg = f"File access requires a regular file with a single link: {path}"
        raise PermissionError(msg)


def _require_same_parent(parent: int, path: Path) -> None:
    """Verify the opened parent still corresponds to the approved filesystem location.

    Args:
        parent (int): Open descriptor for the containing directory.
        path (Path): Canonical absolute path to the file.

    Raises:
        PermissionError: The verified directory moved or was replaced.
        OSError: The parent can no longer be identified by the OS.
    """
    if not os.path.samestat(os.fstat(parent), path.parent.stat(follow_symlinks=False)):
        msg = f"The containing directory changed during file access: {path}"
        raise PermissionError(msg)


def read_regular_file(path: Path, size: int) -> bytes:
    """Read a bounded number of bytes from a canonical absolute file path.

    Args:
        path (Path): Authorized absolute path to a regular file.
        size (int): Nonnegative byte limit for the read.

    Returns:
        bytes: Up to `size` bytes from the opened file.

    Raises:
        OSError: The host lacks safe file traversal or the file is missing or unsafe to open.
        ValueError: The path is invalid or the byte limit is negative.
    """
    if size < 0:
        msg = "The byte limit must be nonnegative"
        raise ValueError(msg)
    if os.stat not in os.supports_follow_symlinks or not hasattr(os, "O_NONBLOCK"):
        msg = "The host cannot open and verify a regular file without following symlinks"
        raise OSError(msg)

    with _open_parent(path) as parent:
        initial = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        _require_regular_file(initial, path)
        # A concurrent change can replace the entry with a FIFO. Nonblocking open avoids waiting on it.
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        with os.fdopen(fd, "rb") as file:
            opened = os.fstat(fd)
            _require_regular_file(opened, path)
            if not os.path.samestat(initial, opened):
                msg = f"The file changed before it could be read: {path}"
                raise PermissionError(msg)
            _require_same_parent(parent, path)
            return file.read(size)


def replace_regular_file(path: Path, data: bytes) -> None:
    """Atomically create or replace a file with a private regular file in the existing parent.

    Args:
        path (Path): Authorized absolute path to a regular file or a new file.
        data (bytes): Complete content of the replacement.

    Raises:
        OSError: The host lacks safe file traversal or the path cannot be written safely.
        ValueError: The path is invalid.
    """
    required = {os.rename, os.stat, os.unlink}
    if not required.issubset(os.supports_dir_fd) or os.stat not in os.supports_follow_symlinks:
        msg = "The host cannot replace a file relative to a verified directory"
        raise OSError(msg)

    with _open_parent(path) as parent:
        with suppress(FileNotFoundError):
            _require_regular_file(os.stat(path.name, dir_fd=parent, follow_symlinks=False), path)
        _require_same_parent(parent, path)
        temp = f".lychd-write-{secrets.token_hex(16)}"
        fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
        try:
            with os.fdopen(fd, "wb") as file:
                file.write(data)
            _require_same_parent(parent, path)
            os.rename(temp, path.name, src_dir_fd=parent, dst_dir_fd=parent)
        finally:
            with suppress(FileNotFoundError):
                os.unlink(temp, dir_fd=parent)
