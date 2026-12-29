"""Describe the paths in force for Nexus Paths.

build_snapshot lists them for Altar. build_own_policy turns LychD's own paths into the rules that a
shared path has to respect. Both read the same table, so they cannot disagree.
"""

import os
import stat
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

from msgspec import UNSET, UnsetType

from lychd.config.settings import CodexMode, LychdSettings
from lychd.domain.altar.nexus.sandbox.paths.schemas import (
    Enforcement,
    EnforcementLayer,
    PathAccess,
    PathEntry,
    PathsSnapshot,
)
from lychd.domain.sandbox.paths.policy import AccessPolicy, AccessRoot
from lychd.system.constants import PATH_LAB_DIR, PATH_POSTGRES_DIR
from lychd.system.paths import SystemPaths


class _OwnPath(NamedTuple):
    """A directory whose access LychD sets itself.

    Attributes:
        name (str): Name shown in Nexus.
        path (Path): Directory, which may not exist yet.
        access (PathAccess): Access that Vessel has.
        reason (str | UnsetType): Why the access is fixed, or UNSET while the operator has opened the Codex.
        users (tuple[str, ...]): Services that use the directory.
        setting (str): Where the path comes from.
    """

    name: str
    path: Path
    access: PathAccess
    reason: str | UnsetType
    users: tuple[str, ...] = ("Vessel",)
    setting: str = "Deployment"


def build_snapshot(
    settings: LychdSettings, paths: SystemPaths, *, mode: CodexMode, loaded_at: datetime
) -> PathsSnapshot:
    """List the operator's paths, then LychD's own.

    Args:
        settings (LychdSettings): Settings in force.
        paths (SystemPaths): LychD's directories on this host.
        mode (CodexMode): Whether Vessel may write the Codex.
        loaded_at (datetime): When Vessel loaded the settings.

    Returns:
        PathsSnapshot: The rules with links resolved, so that Altar can compare paths as text.

    Raises:
        RuntimeError: The home directory cannot be determined.
    """
    home = Path.home().resolve()
    return PathsSnapshot(
        home=str(home),
        entries=(*_operator_entries(settings, home, loaded_at), *_own_entries(settings, paths, home, mode, loaded_at)),
        # Nothing checks the other layers yet, so the report claims only what Vessel does itself.
        enforcement=Enforcement(
            state="unverified",
            layers=(
                EnforcementLayer("Vessel checks", "active"),
                EnforcementLayer("Coffin", "not-configured"),
                EnforcementLayer("Container", "unverified"),
            ),
            checked_at=datetime.now(UTC),
        ),
    )


def build_own_policy(settings: LychdSettings, paths: SystemPaths) -> AccessPolicy:
    """Collect the rules for LychD's own paths, which the operator cannot change.

    Args:
        settings (LychdSettings): Settings in force, which name the models directory.
        paths (SystemPaths): LychD's directories on this host.

    Returns:
        AccessPolicy: LychD's open paths as roots, and the closed and write-protected ones.
    """
    # The Codex stays protected in writable mode too. The mode opens it to Vessel, not to shared paths.
    own_paths = _own_paths(settings, paths, "locked")
    return AccessPolicy(
        roots=tuple(
            AccessRoot(own.path, "rw" if own.access == "read-write" else "ro")
            for own in own_paths
            if own.access != "closed"
        ),
        protected=tuple(own.path for own in own_paths if own.access == "closed"),
        write_protected=(paths.config,),
    )


def _operator_entries(settings: LychdSettings, home: Path, loaded_at: datetime) -> list[PathEntry]:
    """Describe library_sources and work_sources, with a nested path below its parent.

    Args:
        settings (LychdSettings): Settings in force.
        home (Path): Resolved home directory.
        loaded_at (datetime): When Vessel loaded the settings.

    Returns:
        list[PathEntry]: One entry per resolved path.
    """
    # The later entry wins. A path in both lists is read-only, as in check_access.
    sources = {path.resolve(): "work_sources" for path in settings.work_sources}
    sources |= {path.resolve(): "library_sources" for path in settings.library_sources}
    entries: list[PathEntry] = []
    for path, setting in sorted(sources.items()):
        is_folder = _is_folder(path)
        entries.append(
            PathEntry(
                name=path.name or str(path),
                path=_write(_shorten(path, home), is_folder=is_folder),
                resolved_path=_write(path, is_folder=is_folder),
                owner="operator",
                access="read-write" if setting == "work_sources" else "read-only",
                status="missing" if is_folder is None else "active",
                mounted_in=("Vessel",),
                used_by=("Vessel",),
                setting=setting,
                loaded_at=loaded_at,
            )
        )
    return entries


def _own_entries(
    settings: LychdSettings, paths: SystemPaths, home: Path, mode: CodexMode, loaded_at: datetime
) -> list[PathEntry]:
    """Describe the directories that the operator cannot change in Nexus.

    Args:
        settings (LychdSettings): Settings in force.
        paths (SystemPaths): LychD's directories on this host.
        home (Path): Resolved home directory.
        mode (CodexMode): Whether Vessel may write the Codex.
        loaded_at (datetime): When Vessel loaded the settings.

    Returns:
        list[PathEntry]: One entry per directory.
    """
    entries: list[PathEntry] = []
    for own in _own_paths(settings, paths, mode):
        path = own.path.resolve()
        is_codex = own.path == paths.config
        entries.append(
            PathEntry(
                name=own.name,
                path=_write(_shorten(path, home), is_folder=True),
                resolved_path=_write(path, is_folder=True),
                owner="lychd",
                access=own.access,
                status="built-in",
                mounted_in=own.users,
                used_by=own.users,
                setting=own.setting,
                loaded_at=loaded_at,
                fixed_reason=own.reason,
                write_protected=True if is_codex else UNSET,
                warning="Code running in Vessel can change its own settings."
                if is_codex and mode == "writable"
                else UNSET,
            )
        )
    return entries


def _own_paths(settings: LychdSettings, paths: SystemPaths, mode: CodexMode) -> tuple[_OwnPath, ...]:
    """Name LychD's directories and the access that Vessel has to each.

    Args:
        settings (LychdSettings): Settings in force, which name the models directory.
        paths (SystemPaths): LychD's directories on this host.
        mode (CodexMode): Whether Vessel may write the Codex.

    Returns:
        tuple[_OwnPath, ...]: Directories in display order.
    """
    codex = (
        _OwnPath("Settings (Codex)", paths.config, "read-write", UNSET)
        if mode == "writable"
        else _OwnPath(
            "Settings (Codex)", paths.config, "read-only", "The agent must not change the settings that limit it."
        )
    )
    return (
        _OwnPath(
            "Workspace",
            paths.data / PATH_LAB_DIR,
            "read-write",
            "The agent always needs a place to write its own work.",
        ),
        codex,
        _OwnPath(
            "Models",
            settings.models_dir.expanduser(),
            "read-only",
            "Soulstones load their model files from here.",
            users=("Soulstones",),
            setting="models_dir",
        ),
        _OwnPath("Cache", paths.cache, "read-only", "LychD manages the files it can create again."),
        _OwnPath(
            "Database",
            paths.data / PATH_POSTGRES_DIR,
            "closed",
            "It holds the managed PostgreSQL data files. Writing to them directly could corrupt the database.",
            users=("PostgreSQL",),
        ),
        _OwnPath(
            "Host approvals",
            paths.policy_file.parent,
            "closed",
            "It holds what the operator approved for containers.",
            users=(),
        ),
    )


def _is_folder(path: Path) -> bool | None:
    """Tell folders from files without failing on a path that Vessel cannot reach.

    Args:
        path (Path): Resolved path.

    Returns:
        bool | None: True for a folder, False for anything else, or None when nothing can be found there.
    """
    try:
        return stat.S_ISDIR(path.stat().st_mode)
    except OSError:
        return None


def _shorten(path: Path, home: Path) -> Path:
    """Write a path inside the home directory with ~.

    Args:
        path (Path): Resolved path.
        home (Path): Resolved home directory.

    Returns:
        Path: The path under ~, or the unchanged path outside the home directory.
    """
    return Path("~", path.relative_to(home)) if path.is_relative_to(home) else path


def _write(path: Path, *, is_folder: bool | None) -> str:
    """Write a path as Altar expects it, where only a folder ends with a separator.

    Args:
        path (Path): Path to write.
        is_folder (bool | None): Whether the path is a folder, or None when that is unknown.

    Returns:
        str: The path in the host's notation.
    """
    # A filesystem root already ends with the separator.
    return str(path).rstrip(os.sep) + os.sep if is_folder else str(path)
