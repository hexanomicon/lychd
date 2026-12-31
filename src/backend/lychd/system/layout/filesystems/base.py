"""Define `Filesystem`, the disk operations that `LayoutService` needs from a platform."""

from pathlib import Path
from typing import Protocol

from lychd.system.layout.schemas import PathInspection, Storage


class Filesystem(Protocol):
    """Disk access for the layout."""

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

    def mount_points(self) -> tuple[Path, ...]:
        """List every active mount point.

        Returns:
            tuple[Path, ...]: Absolute, resolved paths. Empty when the platform adapter cannot tell.

        Raises:
            OSError: The mounts cannot be read.
        """
        ...

    def is_subvolume(self, path: Path) -> bool:
        """Check whether a path is the top directory of a subvolume.

        Args:
            path (Path): Absolute path of an existing file or directory.

        Returns:
            bool: Whether the path is a subvolume. Symlinks never are.

        Raises:
            OSError: The path cannot be inspected.
        """
        ...

    def create(self, path: Path, storage: Storage) -> str | None:
        """Create a missing folder and its missing parents, readable only by the current user.

        Args:
            path (Path): Absolute path of the folder.
            storage (Storage): Preferred storage. A regular directory is the fallback.

        Returns:
            str | None: Why the preferred storage was not used although the filesystem supports it, or None.

        Raises:
            OSError: A folder cannot be created. The error names the first one that failed.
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
