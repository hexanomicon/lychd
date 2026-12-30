"""Prepare candidate source lists with `share_path` and `unshare_path`."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

from lychd.domain.sandbox.paths.guard import AccessDeniedError, matches_path, resolve_path

if TYPE_CHECKING:
    from pathlib import Path

    from lychd.config.settings import LychdSettings
    from lychd.domain.sandbox.paths.policy import AccessMode, AccessPolicy


def share_path(settings: LychdSettings, raw: Path | str, mode: AccessMode, *, policy: AccessPolicy) -> LychdSettings:
    """Prepare an explicit grant or mode change for a file or directory. Each refusal names its reason.

    Args:
        settings (LychdSettings): Settings from which to copy the candidate.
        raw (Path | str): Existing absolute path or a path beginning with an expandable tilde.
        mode (AccessMode): Read-only (`ro`) or read-write (`rw`) access to request.
        policy (AccessPolicy): LychD's own rules. Its roots keep their access, and its protected paths stay protected.

    Returns:
        LychdSettings: Candidate settings. Active access still depends on the approved runtime profile.

    Raises:
        AccessDeniedError: The path is a filesystem root, one of LychD's own, or overlaps a protected location.
        ValueError: The access mode is invalid, the path is relative, or it names no file or directory.
        OSError: The path cannot be resolved or inspected.
    """
    if mode not in ("ro", "rw"):
        msg = "Source access must be read-only or read-write"
        raise ValueError(msg)
    path = _resolve_source(raw)
    if not (path.is_dir() or path.is_file()):
        msg = "Vessel finds no file or folder at this path."
        raise ValueError(msg)
    if path == path.parent:
        msg = "Sharing the whole disk would remove the boundary."
        raise AccessDeniedError(msg)
    if any(matches_path(root.path, path, descendants=False, conservative=True) for root in policy.roots):
        msg = "LychD sets the access of this path."
        raise AccessDeniedError(msg)
    _refuse_overlap(path, policy.protected, "closed")
    if mode == "rw":
        _refuse_overlap(path, policy.write_protected, "read-only")

    return _candidate(settings, path, mode)


def unshare_path(settings: LychdSettings, raw: Path | str) -> LychdSettings:
    """Remove an explicit grant, even when nothing exists at the path any more.

    Args:
        settings (LychdSettings): Settings from which to copy the candidate.
        raw (Path | str): Absolute path or a path beginning with an expandable tilde.

    Returns:
        LychdSettings: Candidate settings with the matching rule removed. Other grants remain in effect.

    Raises:
        ValueError: The path is relative.
        OSError: The path cannot be resolved.
    """
    return _candidate(settings, _resolve_source(raw), None)


def _resolve_source(raw: Path | str) -> Path:
    """Resolve a path as the operator wrote it.

    Args:
        raw (Path | str): Absolute path or a path beginning with an expandable tilde.

    Returns:
        Path: Canonical path, which may not exist.

    Raises:
        ValueError: The path is relative, or names an unknown home directory.
        OSError: The path cannot be resolved.
    """
    try:
        return resolve_path(raw)
    except (AccessDeniedError, RuntimeError):
        msg = "Use an absolute path or one that begins with ~."
        raise ValueError(msg) from None


def _refuse_overlap(path: Path, roots: tuple[Path, ...], rule: Literal["closed", "read-only"]) -> None:
    """Refuse a path that lies inside a protected one or contains it.

    Args:
        path (Path): Canonical path to share.
        roots (tuple[Path, ...]): Protected paths.
        rule (Literal["closed", "read-only"]): What the protection means, for the message.

    Raises:
        AccessDeniedError: The path overlaps a protected one.
    """
    for root in roots:
        if matches_path(root, path, conservative=True):
            msg = f"LychD keeps {root} {rule}."
            raise AccessDeniedError(msg)
        if matches_path(path, root, conservative=True):
            msg = f"This path contains {root}, which LychD keeps {rule}."
            raise AccessDeniedError(msg)


def _candidate(settings: LychdSettings, path: Path, mode: AccessMode | None) -> LychdSettings:
    """Copy the settings with the specified canonical source replaced or removed.

    Args:
        settings (LychdSettings): The original settings, preserved for the caller.
        path (Path): Canonical source to update.
        mode (AccessMode | None): The requested mode, or None to remove the source.

    Returns:
        LychdSettings: Proposed settings with independent lists.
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
        path (Path): Canonical path requested by the caller.

    Returns:
        bool: Whether the two roots resolve to the same path components.
    """
    try:
        return matches_path(path, resolve_path(root), descendants=False)
    except (OSError, RuntimeError, ValueError):
        return False
