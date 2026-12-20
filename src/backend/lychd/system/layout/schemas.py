"""Plain contracts that describe layout paths and what each command did to them."""

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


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
