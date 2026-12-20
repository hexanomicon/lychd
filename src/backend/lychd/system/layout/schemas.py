"""Plain contracts that describe layout paths and what each command did to them."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from lychd.system.paths import SystemPaths


class Storage(StrEnum):
    """How a layout path is stored on disk."""

    SIMPLE_DIRECTORY = "simple_directory"
    SNAPSHOT_VOLUME = "snapshot_volume"  # postgres/data on Btrfs; a plain folder elsewhere


class DeleteScope(StrEnum):
    """The uninstall option that removes a path; plain uninstall keeps every scope but `ARTIFACTS`."""

    ARTIFACTS = "artifacts"
    DATABASE = "database"
    SNAPSHOTS = "snapshots"
    CONFIG = "config"
    CACHE = "cache"
    CORE = "core"
    COMPOSITIONS = "compositions"
    LAB = "lab"
    CREDENTIALS = "credentials"
    SHARED = "shared"


class InstallPathOutcome(StrEnum):
    """What `install` did to one path."""

    CREATED = "created"
    ALREADY_PRESENT = "already_present"
    CHANGED = "changed"
    NEEDS_ADMIN = "needs_admin"
    BLOCKED = "blocked"


class UninstallPathOutcome(StrEnum):
    """What `uninstall` did to one path."""

    DELETED = "deleted"
    KEPT = "kept"
    NEEDS_ADMIN = "needs_admin"
    BLOCKED = "blocked"


class StatusPathState(StrEnum):
    """What `status` found at one path."""

    PRESENT = "present"
    MISSING = "missing"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class PathSpec:
    """One folder of the desired layout.

    Attributes:
        path (Path): Absolute path under a resolved root.
        scope (DeleteScope): The uninstall option that removes this path.
        storage (Storage): How the path is stored on disk.
    """

    path: Path
    scope: DeleteScope
    storage: Storage = Storage.SIMPLE_DIRECTORY


@dataclass(frozen=True, slots=True)
class PathInspection:
    """What a read-only look at one path found.

    Attributes:
        state (StatusPathState): Whether the path is a usable folder, missing, or in the way.
        reason (str | None): Why the path is blocked, or None when it is not.
    """

    state: StatusPathState
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class LayoutReport:
    """The state of every desired path, as `status` reports it.

    Attributes:
        roots (SystemPaths): Roots the layout was resolved against.
        entries (tuple[tuple[PathSpec, PathInspection], ...]): Each desired path with what was found, parents first.
        database_filesystem (str | None): Filesystem type backing `postgres/data/`, or None when unknown.
        supports_snapshots (bool): Whether that filesystem can hold `postgres/data/` as a snapshot volume.
    """

    roots: SystemPaths
    entries: tuple[tuple[PathSpec, PathInspection], ...]
    database_filesystem: str | None
    supports_snapshots: bool


@dataclass(frozen=True, slots=True)
class PathResult:
    """What an install step did to one path.

    Attributes:
        path (Path): The path acted on.
        outcome (InstallPathOutcome): The result shown for this path.
        reason (str | None): Why the path is blocked, or None when it is not.
        device (int | None): Device of a path this step created, for the install record.
        inode (int | None): Inode of a path this step created, for the install record.
    """

    path: Path
    outcome: InstallPathOutcome
    reason: str | None = None
    device: int | None = None
    inode: int | None = None


@dataclass(frozen=True, slots=True)
class RecordEntry:
    """One path in the install record: proof that LychD created it.

    Attributes:
        path (Path): Absolute path LychD created.
        storage (Storage): How the path was created.
        scope (DeleteScope): The uninstall option that removes it.
        device (int): Device at creation, checked before anything is removed.
        inode (int): Inode at creation, checked before anything is removed.
        created_by (str): `user`, or `admin` once admin steps exist.
    """

    path: Path
    storage: Storage
    scope: DeleteScope
    device: int
    inode: int
    created_by: str = "user"


@dataclass(frozen=True, slots=True)
class InstallReport:
    """What `install` did, path by path.

    Attributes:
        roots (SystemPaths): Roots the layout was resolved against.
        results (tuple[PathResult, ...]): One result per desired path, parents first, then the seeder's results.
    """

    roots: SystemPaths
    results: tuple[PathResult, ...]
