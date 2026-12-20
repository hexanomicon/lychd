"""Decide which folders make up a LychD installation and create them; `LayoutService` is the entry point."""

from pathlib import Path

from lychd.system.constants import (
    PATH_ANIMATORS_DIR,
    PATH_COMPOSITIONS_DIR,
    PATH_CORE_DIR,
    PATH_INSTALL_RECORD,
    PATH_LAB_DIR,
    PATH_PORTALS_DIR,
    PATH_POSTGRES_DATA_DIR,
    PATH_POSTGRES_SNAPSHOTS_DIR,
    PATH_RUNES_DIR,
    PATH_SOULSTONES_DIR,
)
from lychd.system.layout.filesystems.base import Filesystem
from lychd.system.layout.record import add_to_record
from lychd.system.layout.schemas import (
    DeleteScope,
    InstallPathOutcome,
    InstallReport,
    LayoutReport,
    PathResult,
    PathSpec,
    RecordEntry,
    StatusPathState,
    Storage,
)
from lychd.system.layout.seeding import NoSeeder, Seeder
from lychd.system.paths import SystemPaths


class LayoutService:
    """Platform-neutral view of the installation layout for one user's resolved roots."""

    def __init__(self, filesystem: Filesystem, paths: SystemPaths, *, seeder: Seeder | None = None) -> None:
        """Bind the service to a platform adapter and resolved roots.

        Args:
            filesystem (Filesystem): Adapter that does all disk access.
            paths (SystemPaths): Config, data and cache roots, as `get_paths()` returns them.
            seeder (Seeder | None): Writes default files after install; None writes nothing.
        """
        self._filesystem = filesystem
        self._paths = paths
        self._seeder = seeder or NoSeeder()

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

    def install(self) -> InstallReport:
        """Create the missing layout as the current user, record what was created, then run the seeder.

        Existing paths are reported and never recorded. A blocked path skips the paths below it;
        finished work is kept, and a rerun inspects disk again and completes the rest.

        Returns:
            InstallReport: One result per desired path, then the seeder's results.

        Raises:
            RecordError: The install record is damaged, so it was not overwritten.
            OSError: The install record cannot be written.
        """
        results: list[PathResult] = []
        created: list[RecordEntry] = []
        blocked: list[Path] = []
        for spec in self.desired():
            inspection = self._filesystem.inspect_path(spec)
            failed_parent = next((path for path in blocked if path in spec.path.parents), None)
            if failed_parent:
                result = PathResult(spec.path, InstallPathOutcome.BLOCKED, f"skipped: {failed_parent.name}/ is blocked")
            elif inspection.state is StatusPathState.PRESENT:
                result = PathResult(spec.path, InstallPathOutcome.ALREADY_PRESENT)
            elif inspection.state is StatusPathState.BLOCKED:
                result = PathResult(spec.path, InstallPathOutcome.BLOCKED, inspection.reason)
            else:
                result = self._filesystem.ensure_path(spec)
            if result.outcome is InstallPathOutcome.BLOCKED:
                blocked.append(spec.path)
            if result.outcome is InstallPathOutcome.CREATED and result.device is not None and result.inode is not None:
                created.append(RecordEntry(spec.path, spec.storage, spec.scope, result.device, result.inode))
            results.append(result)
        if created:
            add_to_record(self._paths.config / PATH_INSTALL_RECORD, created)
        results += self._seeder.seed(self._paths)
        return InstallReport(self._paths, tuple(results))
