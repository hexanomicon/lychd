"""Linux layout inspection: reads the filesystem type of a path's mount from procfs."""

import re
from pathlib import Path
from typing import Final

from lychd.system.layout.filesystems.generic import GenericFilesystem

_MOUNTS: Final = Path("/proc/self/mounts")
_OCTAL_ESCAPE: Final = re.compile(r"\\([0-7]{3})")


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
        fields = line.split()
        if len(fields) < 3:  # noqa: PLR2004 - device, mount point, type.
            continue
        # procfs escapes spaces and other separators in mount points as octal.
        mount_point = Path(_OCTAL_ESCAPE.sub(lambda match: chr(int(match[1], 8)), fields[1]))
        depth = len(mount_point.parts)
        # A later mount at the same depth shadows the earlier one, hence >=.
        if path.is_relative_to(mount_point) and (best is None or depth >= best[0]):
            best = (depth, fields[2])
    return best[1] if best else None


class LinuxFilesystem(GenericFilesystem):
    """The portable adapter plus filesystem types read from `/proc/self/mounts`."""

    def filesystem_type(self, path: Path) -> str | None:
        """Name the filesystem of the mount backing a path or its nearest existing ancestor.

        Args:
            path (Path): Absolute path that may not exist yet.

        Returns:
            str | None: The filesystem type, or None when procfs cannot be read.
        """
        existing = next((candidate for candidate in (path, *path.parents) if candidate.exists()), path.anchor)
        try:
            mounts = _MOUNTS.read_text(encoding="utf-8")
        except OSError:
            return None
        return mount_type(Path(existing).resolve(), mounts)
