"""Read a bounded UTF-8 preview through a file descriptor verified against the approved roots."""

import os
import stat
import sys
from pathlib import Path
from typing import Final

PREVIEW_LIMIT: Final = 64 * 1024


def _under_root(path: Path, roots: dict[Path, Path]) -> bool:
    """Compare OS-normalized path components, preserving case on case-sensitive Windows directories.

    Args:
        path (Path): Final file location supplied by the operating system.
        roots (dict[Path, Path]): Approved files and directories mapped to their normalized locations.

    Returns:
        bool: Whether the path is approved or belongs to an approved directory.
    """
    return any(path.parts[: len(root.parts)] == root.parts for root in roots.values())


def _opened_path(fd: int) -> Path:
    """Ask the operating system which file was actually opened.

    Args:
        fd (int): Open file descriptor retained for the subsequent read.

    Returns:
        Path: Absolute path of the open file.

    Raises:
        OSError: The platform cannot identify the open file.
    """
    if sys.platform == "win32":
        from lychd.system.windows.file_handle import opened_path

        return opened_path(fd)
    if sys.platform == "darwin":
        import fcntl

        # Darwin's F_GETPATH writes a NUL-terminated path into a MAXPATHLEN buffer.
        return Path(os.fsdecode(fcntl.fcntl(fd, fcntl.F_GETPATH, bytes(1024)).split(b"\0", 1)[0]))
    return Path(f"/proc/self/fd/{fd}").readlink()


def read_preview(path: Path, roots: dict[Path, Path]) -> str:
    """Read an entire regular text file that is approved itself or through a directory above it.

    Args:
        path (Path): Absolute file path supplied by the operator.
        roots (dict[Path, Path]): Configured files and directories mapped to their pinned canonical locations.

    Returns:
        str: The complete UTF-8 text, including its original line endings.

    Raises:
        PermissionError: The path is outside the configured roots or refers to a special file.
        OSError: The file could not be opened or identified by the OS.
        OverflowError: The file exceeds the 64 KiB preview limit.
        UnicodeDecodeError: The data is not valid UTF-8.
    """
    if not path.is_absolute() or ".." in path.parts or not any(path.is_relative_to(root) for root in roots):
        raise PermissionError
    if sys.platform == "win32" and any(os.path.isreserved(part) for part in path.parts[1:]):
        raise PermissionError
    target = path.resolve(strict=True)
    if not _under_root(target, roots) or not target.is_file():
        raise PermissionError
    # A FIFO can replace the file before open. O_NONBLOCK keeps that open from waiting on a writer.
    nonblocking = getattr(os, "O_NONBLOCK", 0)
    with open(target, "rb", opener=lambda name, flags: os.open(name, flags | nonblocking)) as file:
        # A rename or symlink change can invalidate the path check. Verify the handle used for the read.
        fd = file.fileno()
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not _under_root(_opened_path(fd), roots):
            raise PermissionError
        if info.st_size > PREVIEW_LIMIT:
            raise OverflowError
        data = file.read(PREVIEW_LIMIT + 1)
    if len(data) > PREVIEW_LIMIT:
        raise OverflowError
    return data.decode("utf-8")
