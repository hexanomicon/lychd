"""Read filesystem types from procfs and recognize Btrfs subvolumes on Linux."""

import os
import re
from pathlib import Path
from typing import Final

from lychd.system.layout.filesystems.generic import GenericFilesystem

_MOUNTS: Final = Path("/proc/self/mounts")
_OCTAL_ESCAPE: Final = re.compile(r"\\([0-7]{3})")
# Btrfs gives the top directory of every subvolume this inode number.
_SUBVOLUME_INODE: Final = 256


def mount_type(path: Path, mounts: str) -> str | None:
    """Find the filesystem type of the mount that contains a path.

    Args:
        path (Path): Absolute, resolved path.
        mounts (str): Contents of `/proc/self/mounts`.

    Returns:
        str | None: Type of the deepest mount containing the path, or None when none does.
    """
    best: tuple[int, str] | None = None
    for line in mounts.splitlines():
        _, escaped, kind, *_ = line.split()
        # procfs escapes spaces and other separators in mount points as octal.
        mount_point = Path(_OCTAL_ESCAPE.sub(lambda match: chr(int(match[1], 8)), escaped))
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
            return mount_type(existing.resolve(), _MOUNTS.read_text(encoding="utf-8"))
        except OSError:
            return None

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
            return path.stat().st_ino == _SUBVOLUME_INODE
        except FileNotFoundError:
            return True
        except OSError:
            return False
