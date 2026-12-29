"""Define `Filesystem`, the disk operations that `LayoutService` needs from a platform."""

from pathlib import Path
from typing import Protocol

from lychd.system.layout.schemas import PathInspection


class Filesystem(Protocol):
    """Read-only disk access for the layout."""

    def inspect_path(self, root: Path, relative: Path) -> PathInspection:
        """Report what is at a layout folder without changing the disk.

        The user may symlink the root itself. A symlink below the root is reported as blocked.

        Args:
            root (Path): Absolute path of the user directory that holds the folder.
            relative (Path): Location under the root. An empty path is the root itself.

        Returns:
            PathInspection: Present, missing, or blocked with a reason.
        """
        ...

    def filesystem_type(self, path: Path) -> str | None:
        """Name the filesystem that holds a path or its nearest existing parent.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            str | None: Filesystem type, such as `btrfs`, or None when unknown.
        """
        ...

    def supports_snapshots(self, path: Path) -> bool:
        """Check whether a folder is, or can be created as, a subvolume.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            bool: False for an existing regular directory, even on Btrfs.
        """
        ...
