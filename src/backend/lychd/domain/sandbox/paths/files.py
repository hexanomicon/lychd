"""Read and replace text files permitted by a workload's approved path policy."""

from dataclasses import dataclass
from pathlib import Path

from lychd.domain.sandbox.paths.guard import check_access
from lychd.domain.sandbox.paths.policy import AccessPolicy
from lychd.system.file_access import read_regular_file, replace_regular_file


@dataclass(frozen=True, slots=True)
class FileText:
    """The approved path, bounded UTF-8 content, and whether bytes were omitted."""

    path: Path
    text: str
    truncated: bool


def read_file(policy: AccessPolicy, path: Path | str, *, max_bytes: int, cwd: Path | None = None) -> FileText:
    """Read at most the requested number of bytes from an approved regular file.

    Incomplete or invalid UTF-8 sequences are replaced during decoding.

    Args:
        policy (AccessPolicy): The approved profile for the operation.
        path (Path | str): Path to the file.
        max_bytes (int): Nonnegative limit in bytes, before UTF-8 decoding.
        cwd (Path | None): Override for the policy's workspace when resolving a relative path.

    Returns:
        FileText: Resolved path, decoded content, and a flag for omitted bytes.

    Raises:
        PermissionError: The profile denies the operation or the file is unsafe to open.
        OSError: The path cannot be opened, or the host lacks the required file operations.
        ValueError: The byte limit is negative.
    """
    if max_bytes < 0:
        msg = "The byte limit must be nonnegative"
        raise ValueError(msg)
    target = check_access(policy, path, cwd=cwd)
    data = read_regular_file(target, max_bytes + 1)
    return FileText(target, data[:max_bytes].decode("utf-8", errors="replace"), len(data) > max_bytes)


def write_file(policy: AccessPolicy, path: Path | str, content: str, *, cwd: Path | None = None) -> Path:
    """Create or replace an approved regular file with UTF-8 content in an existing directory.

    Args:
        policy (AccessPolicy): The approved profile for the operation.
        path (Path | str): Path to the file, with an existing parent directory.
        content (str): Text to encode and write.
        cwd (Path | None): Override for the policy's workspace when resolving a relative path.

    Returns:
        Path: Canonical path of the new file.

    Raises:
        PermissionError: The profile denies the operation or the file is unsafe to replace.
        OSError: The path cannot be written, or the host lacks the required file operations.
    """
    target = check_access(policy, path, "rw", cwd=cwd)
    replace_regular_file(target, content.encode("utf-8"))
    return target
