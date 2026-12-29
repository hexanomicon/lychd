"""Plain contracts that describe the layout folders and what was found on disk."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from lychd.system.paths import SystemPaths


class Root(StrEnum):
    """The user directory that holds a layout folder."""

    CONFIG = "config"
    DATA = "data"
    CACHE = "cache"

    def locate(self, roots: SystemPaths) -> Path:
        """Pick this root from one user's resolved directories.

        Args:
            roots (SystemPaths): Directories returned by `get_paths()`.

        Returns:
            Path: Absolute path of this root.
        """
        match self:
            case Root.CONFIG:
                return roots.config
            case Root.DATA:
                return roots.data
            case Root.CACHE:
                return roots.cache


class Storage(StrEnum):
    """How install should store a layout folder."""

    DIRECTORY = "directory"
    SUBVOLUME = "subvolume"  # A Btrfs subvolume where supported, a regular directory elsewhere.


class UninstallScope(StrEnum):
    """Group of folders that uninstall keeps or removes together."""

    ARTIFACTS = "artifacts"
    CACHE = "cache"
    COMPOSITIONS = "compositions"
    CONFIG = "config"
    CORE = "core"
    DATABASE = "database"
    LAB = "lab"
    SNAPSHOTS = "snapshots"


class PathState(StrEnum):
    """What the disk holds where a layout folder belongs."""

    PRESENT = "present"
    MISSING = "missing"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class PathSpec:
    """One expected folder, independent of any user.

    Attributes:
        root (Root): User directory that holds the folder.
        relative (Path): Location under the root. An empty path is the root itself.
        scope (UninstallScope): Group that decides whether uninstall removes the folder.
        storage (Storage): How install should store the folder.
    """

    root: Root
    relative: Path
    scope: UninstallScope
    storage: Storage = Storage.DIRECTORY


@dataclass(frozen=True, slots=True)
class PathInspection:
    """What a read-only look at one folder found.

    Attributes:
        state (PathState): Whether the folder is usable, missing or blocked.
        reason (str | None): Why the folder is blocked. None in every other state.
    """

    state: PathState
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class LayoutEntry:
    """One expected folder compared with the disk.

    Attributes:
        root (Path): Absolute path of the user directory that holds the folder.
        spec (PathSpec): The expected folder.
        inspection (PathInspection): What the disk holds.
    """

    root: Path
    spec: PathSpec
    inspection: PathInspection


@dataclass(frozen=True, slots=True)
class LayoutReport:
    """The whole layout compared with the disk.

    Attributes:
        entries (tuple[LayoutEntry, ...]): Every expected folder, parents first.
        database_filesystem (str | None): Filesystem type that holds the database, or None when unknown.
        supports_snapshots (bool): Whether the database folder is, or can be created as, a subvolume.
    """

    entries: tuple[LayoutEntry, ...]
    database_filesystem: str | None
    supports_snapshots: bool
