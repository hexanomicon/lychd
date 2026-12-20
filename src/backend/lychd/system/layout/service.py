"""Decide which folders make up a LychD installation; `LayoutService` is the entry point."""

from lychd.system.constants import (
    PATH_ANIMATORS_DIR,
    PATH_COMPOSITIONS_DIR,
    PATH_CORE_DIR,
    PATH_LAB_DIR,
    PATH_PORTALS_DIR,
    PATH_POSTGRES_DATA_DIR,
    PATH_POSTGRES_SNAPSHOTS_DIR,
    PATH_RUNES_DIR,
    PATH_SOULSTONES_DIR,
)
from lychd.system.layout.filesystems.base import Filesystem
from lychd.system.layout.schemas import DeleteScope, LayoutReport, PathSpec, StatusPathState, Storage
from lychd.system.paths import SystemPaths


class LayoutService:
    """Platform-neutral view of the installation layout for one user's resolved roots."""

    def __init__(self, filesystem: Filesystem, paths: SystemPaths) -> None:
        """Bind the service to a platform adapter and resolved roots.

        Args:
            filesystem (Filesystem): Adapter that does all disk access.
            paths (SystemPaths): Config, data and cache roots, as `get_paths()` returns them.
        """
        self._filesystem = filesystem
        self._paths = paths

    def desired(self) -> tuple[PathSpec, ...]:
        """List every folder of the layout, parents before children, without touching disk.

        The config and data roots and `postgres/` are left out: on macOS config and data share
        one root, and `postgres/` holds two scopes, so no single scope may remove them. Creating
        a listed path creates its missing parents. `lychd.toml` is a file and belongs to the seeder.

        Returns:
            tuple[PathSpec, ...]: The desired paths, each with its delete scope and storage.
        """
        config, data, cache = self._paths
        return (
            PathSpec(config / PATH_RUNES_DIR, DeleteScope.CONFIG),
            PathSpec(config / PATH_ANIMATORS_DIR, DeleteScope.CONFIG),
            PathSpec(config / PATH_SOULSTONES_DIR, DeleteScope.CONFIG),
            PathSpec(config / PATH_PORTALS_DIR, DeleteScope.CONFIG),
            PathSpec(data / PATH_CORE_DIR, DeleteScope.CORE),
            PathSpec(data / PATH_COMPOSITIONS_DIR, DeleteScope.COMPOSITIONS),
            PathSpec(data / PATH_LAB_DIR, DeleteScope.LAB),
            PathSpec(data / PATH_POSTGRES_DATA_DIR, DeleteScope.DATABASE, Storage.SNAPSHOT_VOLUME),
            PathSpec(data / PATH_POSTGRES_SNAPSHOTS_DIR, DeleteScope.SNAPSHOTS),
            PathSpec(cache, DeleteScope.CACHE),
        )

    def plan_install(self) -> tuple[PathSpec, ...]:
        """List the desired paths that install would create, parents first, without changing disk.

        Returns:
            tuple[PathSpec, ...]: Paths that are missing now; present and blocked paths are left out.
        """
        return tuple(
            spec for spec in self.desired() if self._filesystem.inspect_path(spec).state is StatusPathState.MISSING
        )

    def status(self) -> LayoutReport:
        """Inspect every desired path and the database's filesystem without changing disk.

        Returns:
            LayoutReport: Each path with what was found, and whether snapshots are available.
        """
        database = self._paths.data / PATH_POSTGRES_DATA_DIR
        return LayoutReport(
            roots=self._paths,
            entries=tuple((spec, self._filesystem.inspect_path(spec)) for spec in self.desired()),
            database_filesystem=self._filesystem.filesystem_type(database),
            supports_snapshots=self._filesystem.supports_snapshots(database),
        )
