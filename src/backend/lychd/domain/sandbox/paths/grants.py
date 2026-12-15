"""Prepare candidate source lists with `share_path` and `unshare_path`."""

from __future__ import annotations

from typing import TYPE_CHECKING

from lychd.domain.sandbox.paths.guard import AccessDeniedError, matches_path, resolve_path

if TYPE_CHECKING:
    from pathlib import Path

    from lychd.config.components.sandbox import MountSettings
    from lychd.domain.sandbox.paths.policy import AccessMode, AccessPolicy


def share_path(settings: MountSettings, raw: Path | str, mode: AccessMode, *, policy: AccessPolicy) -> MountSettings:
    """Prepare an explicit directory grant or mode change for later activation.

    Args:
        settings (MountSettings): Settings from which to copy the candidate.
        raw (Path | str): Existing absolute directory or a path beginning with an expandable tilde.
        mode (AccessMode): Read-only (`ro`) or read-write (`rw`) access to request.
        policy (AccessPolicy): Selected profile whose protected paths constrain the request.

    Returns:
        MountSettings: Candidate settings. Active access still depends on the approved runtime profile.

    Raises:
        AccessDeniedError: The path is relative, a filesystem root, or overlaps a protected location.
        ValueError: The access mode is invalid or the path is not an existing directory.
        RuntimeError: The requested home directory could not be determined.
        OSError: The path cannot be resolved.
    """
    if mode not in ("ro", "rw"):
        msg = "Source access must be read-only or read-write"
        raise ValueError(msg)
    path = resolve_path(raw)
    if not path.is_dir():
        msg = "A shared source must be an existing directory"
        raise ValueError(msg)
    if path == path.parent:
        msg = "A filesystem root cannot be shared"
        raise AccessDeniedError(msg)

    denied = (*policy.protected, *policy.write_protected) if mode == "rw" else policy.protected
    if any(
        matches_path(root, path, conservative=True) or matches_path(path, root, conservative=True) for root in denied
    ):
        msg = "The proposed grant overlaps a protected path"
        raise AccessDeniedError(msg)

    return _candidate(settings, path, mode)


def unshare_path(settings: MountSettings, raw: Path | str) -> MountSettings:
    """Remove an explicit grant, allowing entries for missing directories to be removed.

    Args:
        settings (MountSettings): Settings from which to copy the candidate.
        raw (Path | str): Absolute directory or a path beginning with an expandable tilde.

    Returns:
        MountSettings: Candidate settings with the matching rule removed. Other grants remain in effect.

    Raises:
        AccessDeniedError: The path is relative.
        RuntimeError: The requested home directory could not be determined.
        OSError: The path cannot be resolved.
    """
    return _candidate(settings, resolve_path(raw), None)


def _candidate(settings: MountSettings, path: Path, mode: AccessMode | None) -> MountSettings:
    """Copy the settings with the specified canonical source replaced or removed.

    Args:
        settings (MountSettings): The original settings, preserved for the caller.
        path (Path): Canonical source directory to update.
        mode (AccessMode | None): The requested mode, or None to remove the source.

    Returns:
        MountSettings: Proposed settings with independent lists.
    """
    library = [root for root in settings.library_sources if not _same_root(root, path)]
    work = [root for root in settings.work_sources if not _same_root(root, path)]
    if mode == "ro":
        library.append(path)
    elif mode == "rw":
        work.append(path)
    return settings.model_copy(update={"library_sources": library, "work_sources": work}, deep=True)


def _same_root(root: Path, path: Path) -> bool:
    """Identify an exact explicit grant while preserving unrelated legacy entries.

    Args:
        root (Path): Source as stored in settings.
        path (Path): Canonical directory requested by the caller.

    Returns:
        bool: Whether the two roots resolve to the same path components.
    """
    try:
        return matches_path(path, resolve_path(root), descendants=False)
    except (OSError, RuntimeError, ValueError):
        return False
