"""Portable layout inspection with `os` and `pathlib`."""

import stat
from pathlib import Path

from lychd.system.layout.schemas import PathInspection, PathSpec, StatusPathState


class GenericFilesystem:
    """Inspect paths on any platform; knows no filesystem types, so offers no snapshots."""

    def inspect_path(self, spec: PathSpec) -> PathInspection:
        """Report what is at a desired path without following a symlink at it.

        Args:
            spec (PathSpec): The desired path to look at.

        Returns:
            PathInspection: Present for a real folder, missing, or blocked with a reason.
        """
        try:
            mode = spec.path.lstat().st_mode
        except FileNotFoundError:
            return PathInspection(StatusPathState.MISSING)
        except OSError as error:
            return PathInspection(StatusPathState.BLOCKED, error.strerror or type(error).__name__)
        if stat.S_ISDIR(mode):
            return PathInspection(StatusPathState.PRESENT)
        reason = "a symlink is in the way" if stat.S_ISLNK(mode) else "a file is in the way"
        return PathInspection(StatusPathState.BLOCKED, reason)

    def filesystem_type(self, path: Path) -> str | None:  # noqa: ARG002 - Protocol method.
        """Report that this adapter cannot read filesystem types.

        Args:
            path (Path): Ignored.

        Returns:
            str | None: Always None.
        """
        return None

    def supports_snapshots(self, path: Path) -> bool:
        """Check whether the mount backing a path is Btrfs.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            bool: Whether the filesystem type is `btrfs`.
        """
        return self.filesystem_type(path) == "btrfs"
