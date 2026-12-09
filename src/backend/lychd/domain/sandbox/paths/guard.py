"""Resolve a requested path and enforce the approved profile's sharing rules."""

import sys
from pathlib import Path
from typing import Final
from unicodedata import normalize

from lychd.domain.sandbox.paths.policy import AccessMode, AccessPolicy

_PLATFORM_MAY_ALIAS_NAMES: Final = sys.platform in {"darwin", "win32"}


class AccessDeniedError(PermissionError):
    """The active profile does not authorize an operation on the requested path."""


def resolve_path(path: Path | str, cwd: Path | None = None, *, expand_user: bool = True) -> Path:
    """Resolve a path against the supplied workspace or working directory.

    Args:
        path (Path | str): Relative or absolute path requested by the caller.
        cwd (Path | None): Absolute base directory required for a relative path.
        expand_user (bool): Expand a leading home reference. Disable this for literal command arguments.

    Returns:
        Path: Absolute path with symlinks and relative components resolved.

    Raises:
        AccessDeniedError: A relative path has no explicit absolute base or is partially qualified.
    """
    candidate = Path(path)
    if expand_user:
        candidate = candidate.expanduser()
    if not candidate.is_absolute():
        if candidate.anchor or cwd is None or not cwd.is_absolute():
            msg = "Relative paths require an explicit absolute working directory"
            raise AccessDeniedError(msg)
        candidate = cwd / candidate
    return candidate.resolve()


def _caseless(part: str) -> str:
    """Normalize a path component for conservative denial matching.

    Args:
        part (str): Path component returned by the host.

    Returns:
        str: Canonically decomposed and case-folded component.
    """
    return normalize("NFD", normalize("NFD", part).casefold())


def matches_path(root: Path, path: Path, *, descendants: bool = True, conservative: bool = False) -> bool:
    """Compare canonical path components using the selected scope and spelling rules.

    Args:
        root (Path): Approved or protected path.
        path (Path): Resolved location to check.
        descendants (bool): Match the path and its descendants, or only the path itself.
        conservative (bool): Match alternative spellings for denials on platforms with case or Unicode aliases.

    Returns:
        bool: Whether the resolved location is within the root's scope.
    """
    requested = path.parts[: len(root.parts)] if descendants else path.parts
    if conservative and _PLATFORM_MAY_ALIAS_NAMES:
        return tuple(map(_caseless, requested)) == tuple(map(_caseless, root.parts))
    return requested == root.parts


def check_access(
    policy: AccessPolicy,
    path: Path | str,
    needed: AccessMode = "ro",
    *,
    cwd: Path | None = None,
    expand_user: bool = True,
) -> Path:
    """Check the requested access against the active profile and return the resolved path.

    An explicit denial has priority. The most specific approved root decides write access.
    Conflicting approvals for the same location allow reads only.

    Args:
        policy (AccessPolicy): The approved profile for the operation.
        path (Path | str): Relative or absolute path requested by the caller.
        needed (AccessMode): Read-only (`ro`) or read-write (`rw`) access.
        cwd (Path | None): Override for the policy's workspace when resolving a relative path.
        expand_user (bool): Expand a leading home reference before checking access.

    Returns:
        Path: Canonical path approved for the requested operation.

    Raises:
        AccessDeniedError: The path is not approved for the requested access or cannot be resolved from a base.
        ValueError: The requested access mode is invalid.
    """
    if needed not in ("ro", "rw"):
        msg = "Requested access must be read-only or read-write"
        raise ValueError(msg)
    target = resolve_path(path, cwd if cwd is not None else policy.workspace, expand_user=expand_user)
    if any(matches_path(root, target, conservative=True) for root in policy.protected):
        msg = "The path is protected by the active profile"
        raise AccessDeniedError(msg)
    matches = tuple(root for root in policy.roots if matches_path(root.path, target, descendants=root.is_directory))
    if not matches:
        msg = "The path is outside the approved roots"
        raise AccessDeniedError(msg)
    if needed == "ro":
        return target
    depth = max(len(root.path.parts) for root in matches)
    # Compare spelling aliases only for restrictions, so this check cannot create a new grant.
    if any(matches_path(root, target, conservative=True) for root in policy.write_protected) or any(
        root.access == "ro"
        and len(root.path.parts) >= depth
        and matches_path(root.path, target, descendants=root.is_directory, conservative=True)
        for root in policy.roots
    ):
        msg = "The path is read-only in the active profile"
        raise AccessDeniedError(msg)
    return target
