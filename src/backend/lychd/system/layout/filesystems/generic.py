"""Portable layout inspection with `os` and `pathlib`."""

import stat
from pathlib import Path

from lychd.system.layout.schemas import InstallPathOutcome, PathInspection, PathResult, PathSpec, StatusPathState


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

    def ensure_path(self, spec: PathSpec) -> PathResult:
        """Create a missing folder and its missing parents; safe to repeat.

        Args:
            spec (PathSpec): The desired folder.

        Returns:
            PathResult: Created with the new folder's device and inode, already present, or blocked with a reason.
        """
        try:
            spec.path.mkdir(parents=True)
        except FileExistsError:
            # Something appeared since inspection, or a symlink sits here; mkdir did not follow it.
            inspection = self.inspect_path(spec)
            if inspection.state is StatusPathState.PRESENT:
                return PathResult(spec.path, InstallPathOutcome.ALREADY_PRESENT)
            return PathResult(spec.path, InstallPathOutcome.BLOCKED, inspection.reason)
        except OSError as error:
            return PathResult(spec.path, InstallPathOutcome.BLOCKED, error.strerror or type(error).__name__)
        info = spec.path.lstat()
        return PathResult(spec.path, InstallPathOutcome.CREATED, device=info.st_dev, inode=info.st_ino)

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
