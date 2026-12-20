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
from lychd.system.layout.schemas import DeleteScope, PathSpec, Storage
from lychd.system.paths import SystemPaths


class LayoutService:
    """Platform-neutral view of the installation layout for one user's resolved roots."""

    def __init__(self, paths: SystemPaths) -> None:
        """Bind the service to resolved roots.

        Args:
            paths (SystemPaths): Config, data and cache roots, as `get_paths()` returns them.
        """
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
