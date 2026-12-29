"""Define the installation layout and compare it with the disk.

`LAYOUT` is the only list of managed folders. `LayoutService.status` inspects them for one user.
"""

from pathlib import Path
from typing import Final

from lychd.system.constants import (
    PATH_ANIMATORS_DIR,
    PATH_COMPOSITIONS_DIR,
    PATH_CORE_DIR,
    PATH_LAB_DIR,
    PATH_PORTALS_DIR,
    PATH_POSTGRES_DATA_DIR,
    PATH_POSTGRES_SNAPSHOTS_DIR,
    PATH_REACTOR_DIR,
    PATH_RUNES_DIR,
    PATH_SOULSTONES_DIR,
)
from lychd.system.layout.filesystems.base import Filesystem
from lychd.system.layout.schemas import LayoutEntry, LayoutReport, PathSpec, Root, Storage, UninstallScope
from lychd.system.paths import SystemPaths

# Parents come before children. The config and data roots and postgres/ are left out because several
# scopes share them, so no single scope may remove them.
LAYOUT: Final[tuple[PathSpec, ...]] = (
    PathSpec(Root.CONFIG, PATH_RUNES_DIR, UninstallScope.CONFIG),
    PathSpec(Root.CONFIG, PATH_ANIMATORS_DIR, UninstallScope.CONFIG),
    PathSpec(Root.CONFIG, PATH_SOULSTONES_DIR, UninstallScope.CONFIG),
    PathSpec(Root.CONFIG, PATH_PORTALS_DIR, UninstallScope.CONFIG),
    PathSpec(Root.DATA, PATH_REACTOR_DIR, UninstallScope.ARTIFACTS),
    PathSpec(Root.DATA, PATH_CORE_DIR, UninstallScope.CORE),
    PathSpec(Root.DATA, PATH_COMPOSITIONS_DIR, UninstallScope.COMPOSITIONS),
    PathSpec(Root.DATA, PATH_LAB_DIR, UninstallScope.LAB),
    PathSpec(Root.DATA, PATH_POSTGRES_DATA_DIR, UninstallScope.DATABASE, Storage.SUBVOLUME),
    PathSpec(Root.DATA, PATH_POSTGRES_SNAPSHOTS_DIR, UninstallScope.SNAPSHOTS),
    PathSpec(Root.CACHE, Path(), UninstallScope.CACHE),
)


class LayoutService:
    """Compare the layout with the disk for one user."""

    def __init__(self, filesystem: Filesystem, roots: SystemPaths) -> None:
        """Bind the service to a platform adapter and one user's directories.

        Args:
            filesystem (Filesystem): Adapter that does all disk access.
            roots (SystemPaths): Directories returned by `get_paths()`.
        """
        self._filesystem = filesystem
        self._roots = roots

    def status(self) -> LayoutReport:
        """Inspect every layout folder and the database filesystem without changing the disk.

        Returns:
            LayoutReport: Every folder with what was found, and whether snapshots are possible.
        """
        database = self._roots.data / PATH_POSTGRES_DATA_DIR
        entries: list[LayoutEntry] = []
        for spec in LAYOUT:
            root = spec.root.locate(self._roots)
            entries.append(LayoutEntry(root, spec, self._filesystem.inspect_path(root, spec.relative)))
        return LayoutReport(
            entries=tuple(entries),
            database_filesystem=self._filesystem.filesystem_type(database),
            supports_snapshots=self._filesystem.supports_snapshots(database),
        )
