"""The `Filesystem` protocol: the disk operations `LayoutService` needs from a platform."""

from pathlib import Path
from typing import Protocol

from lychd.system.layout.schemas import PathInspection, PathResult, PathSpec


class Filesystem(Protocol):
    """Disk access for the layout; every change to disk goes through here."""

    def inspect_path(self, spec: PathSpec) -> PathInspection:
        """Report what is at a desired path without changing disk or following symlinks.

        Args:
            spec (PathSpec): The desired path to look at.

        Returns:
            PathInspection: Present, missing, or blocked with a reason.
        """
        ...

    def ensure_path(self, spec: PathSpec) -> PathResult:
        """Create a missing desired path; safe to repeat, and never takes over what is already there.

        Args:
            spec (PathSpec): The desired path.

        Returns:
            PathResult: Created with its device and inode, already present, or blocked with a reason.
        """
        ...

    def filesystem_type(self, path: Path) -> str | None:
        """Name the filesystem of the mount that backs a path or its nearest existing ancestor.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            str | None: The filesystem type, such as `btrfs`, or None when it cannot be read.
        """
        ...

    def supports_snapshots(self, path: Path) -> bool:
        """Check whether the mount backing a path can hold a snapshot volume.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            bool: Whether `Storage.SNAPSHOT_VOLUME` can be used at this path.
        """
        ...
