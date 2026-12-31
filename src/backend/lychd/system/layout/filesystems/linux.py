"""Read mounts from procfs, and recognize and create Btrfs subvolumes on Linux."""

import os
import re
import subprocess
from pathlib import Path
from typing import Final

from lychd.system.layout.filesystems.generic import GenericFilesystem
from lychd.system.layout.schemas import Storage

_MOUNTS: Final = Path("/proc/self/mounts")
_OCTAL_ESCAPE: Final = re.compile(r"\\([0-7]{3})")
# Btrfs gives the top directory of every subvolume this inode number.
_SUBVOLUME_INODE: Final = 256


def _read_mounts() -> str:
    """Read the mount table of this process.

    Returns:
        str: Contents of `/proc/self/mounts`.

    Raises:
        OSError: procfs cannot be read.
    """
    # A mount point can hold any bytes. pathlib represents invalid UTF-8 the same way.
    return _MOUNTS.read_text(encoding="utf-8", errors="surrogateescape")


def _mounts(table: str) -> list[tuple[Path, str]]:
    """Parse mount points and filesystem types.

    Args:
        table (str): Contents of `/proc/self/mounts`.

    Returns:
        list[tuple[Path, str]]: Mount point and filesystem type, in mount order.
    """
    mounts: list[tuple[Path, str]] = []
    for line in table.splitlines():
        _, escaped, kind, *_ = line.split()
        # procfs escapes spaces and other separators in mount points as octal.
        mounts.append((Path(_OCTAL_ESCAPE.sub(lambda match: chr(int(match[1], 8)), escaped)), kind))
    return mounts


def mount_type(path: Path, mounts: str) -> str | None:
    """Find the filesystem type of the mount that contains a path.

    Args:
        path (Path): Absolute, resolved path.
        mounts (str): Contents of `/proc/self/mounts`.

    Returns:
        str | None: Type of the deepest mount containing the path, or None when none does.
    """
    best: tuple[int, str] | None = None
    for mount_point, kind in _mounts(mounts):
        depth = len(mount_point.parts)
        # A later mount at the same depth shadows the earlier one, hence >=.
        if path.is_relative_to(mount_point) and (best is None or depth >= best[0]):
            best = (depth, kind)
    return best[1] if best else None


class LinuxFilesystem(GenericFilesystem):
    """Portable adapter plus filesystem types and Btrfs subvolumes."""

    def filesystem_type(self, path: Path) -> str | None:
        """Name the filesystem that holds a path or its nearest existing parent.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            str | None: Filesystem type, or None when procfs cannot be read.
        """
        # os.path.exists reports an unreadable parent as missing on every supported Python version.
        existing = next(parent for parent in (path, *path.parents) if os.path.exists(parent))  # noqa: PTH110
        try:
            return mount_type(existing.resolve(), _read_mounts())
        except OSError:
            return None

    def mount_points(self) -> tuple[Path, ...]:
        """List every mount point in this process's view, including bind mounts.

        Returns:
            tuple[Path, ...]: Absolute, resolved paths.

        Raises:
            OSError: procfs cannot be read.
        """
        return tuple(path for path, _ in _mounts(_read_mounts()))

    def is_subvolume(self, path: Path) -> bool:
        """Check for the inode number that Btrfs gives every subvolume.

        Args:
            path (Path): Absolute path of an existing file or directory.

        Returns:
            bool: Whether the path is a Btrfs subvolume.

        Raises:
            OSError: The path cannot be inspected.
        """
        # Other filesystems can use the same number for an ordinary file.
        return path.lstat().st_ino == _SUBVOLUME_INODE and self.filesystem_type(path) == "btrfs"

    def create(self, path: Path, storage: Storage) -> str | None:
        """Create a missing folder with mode 0700, as a subvolume where requested and possible.

        Args:
            path (Path): Absolute path of the folder.
            storage (Storage): Preferred storage. A regular directory is the fallback.

        Returns:
            str | None: Why Btrfs could not create the subvolume, or None.

        Raises:
            OSError: A folder cannot be created. The error names the first one that failed.
        """
        if storage is not Storage.SUBVOLUME or self.filesystem_type(path) != "btrfs":
            return super().create(path, storage)
        super().create(path.parent, Storage.DIRECTORY)
        try:
            subprocess.run(  # noqa: S603 - fixed program and an absolute path
                ["btrfs", "subvolume", "create", str(path)],  # noqa: S607 - its location differs between distributions
                capture_output=True,
                text=True,
                check=True,
            )
        except FileNotFoundError:
            problem = "the btrfs command is missing. Install btrfs-progs"
        except (OSError, subprocess.CalledProcessError) as error:
            detail = error.stderr if isinstance(error, subprocess.CalledProcessError) else error
            problem = f"btrfs could not create a subvolume: {str(detail).strip()}"
        else:
            path.chmod(0o700)
            return None
        super().create(path, Storage.DIRECTORY)
        return (
            f"{path} is on Btrfs, but {problem}. A regular directory was created, so PostgreSQL snapshots are "
            f"unavailable. While it is still empty, fix the problem, remove it with rmdir and run lychd install again."
        )

    def supports_snapshots(self, path: Path) -> bool:
        """Check whether a folder is a Btrfs subvolume, or is missing on Btrfs.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            bool: False outside Btrfs and for an existing regular directory.
        """
        if self.filesystem_type(path) != "btrfs":
            return False
        try:
            return self.is_subvolume(path)
        except FileNotFoundError:
            return True
        except OSError:
            return False
