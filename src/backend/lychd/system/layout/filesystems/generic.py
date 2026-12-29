"""Inspect and create layout folders with the standard library on any platform."""

import stat
from itertools import accumulate
from pathlib import Path

from lychd.system.layout.filesystems.base import Filesystem
from lychd.system.layout.schemas import PathInspection, PathState, Storage


class GenericFilesystem(Filesystem):
    """Portable adapter that knows no filesystem types and offers no snapshots."""

    def inspect_path(self, root: Path, relative: Path) -> PathInspection:
        """Check the root and every folder below it, stopping at the first that is missing or blocked.

        Args:
            root (Path): Absolute path of the user directory that holds the folder.
            relative (Path): Location under the root. An empty path is the root itself.

        Returns:
            PathInspection: Present, missing, or blocked with a reason that names the obstacle.
        """
        for path in accumulate(relative.parts, Path.joinpath, initial=root):
            try:
                mode = path.lstat().st_mode
                if path == root and stat.S_ISLNK(mode):
                    if not path.exists():
                        return PathInspection(PathState.BLOCKED, f"{path.name} is a broken symlink")
                    mode = path.stat().st_mode
            except FileNotFoundError:
                return PathInspection(PathState.MISSING)
            except OSError as error:
                return PathInspection(PathState.BLOCKED, f"{path.name}: {error.strerror or type(error).__name__}")
            if stat.S_ISLNK(mode):
                return PathInspection(PathState.BLOCKED, f"{path.name} is a symlink")
            if not stat.S_ISDIR(mode):
                return PathInspection(PathState.BLOCKED, f"{path.name} is not a directory")
        return PathInspection(PathState.PRESENT)

    def filesystem_type(self, path: Path) -> str | None:  # noqa: ARG002 - Protocol method.
        """Report that the filesystem type is unknown.

        Args:
            path (Path): Ignored.

        Returns:
            str | None: Always None.
        """
        return None

    def mount_points(self) -> tuple[Path, ...]:
        """Report that mount points are unknown.

        Returns:
            tuple[Path, ...]: Always empty.
        """
        return ()

    def is_subvolume(self, path: Path) -> bool:  # noqa: ARG002 - Protocol method.
        """Report that subvolumes are unknown.

        Args:
            path (Path): Ignored.

        Returns:
            bool: Always False.
        """
        return False

    def create(self, path: Path, storage: Storage) -> str | None:  # noqa: ARG002 - Protocol method.
        """Create a missing folder and its missing parents with mode 0700.

        `Path.mkdir` applies its mode only to the last folder, so each parent is created separately.

        Args:
            path (Path): Absolute path of the folder.
            storage (Storage): Ignored. Every folder is a regular directory.

        Returns:
            str | None: Always None.

        Raises:
            OSError: A folder cannot be created. The error names the first one that failed.
        """
        for folder in (*reversed(path.parents), path):
            if not folder.is_dir():
                folder.mkdir(mode=0o700)
        return None

    def supports_snapshots(self, path: Path) -> bool:  # noqa: ARG002 - Protocol method.
        """Report that snapshots are unavailable.

        Args:
            path (Path): Ignored.

        Returns:
            bool: Always False.
        """
        return False
