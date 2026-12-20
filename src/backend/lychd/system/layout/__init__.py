"""The folders LychD installs on a host and the scope that removes each one.

`schemas` holds the plain contracts: `PathSpec`, `Storage`, `DeleteScope` and the per-command outcomes.
`service.LayoutService.desired` lists the full layout for resolved `SystemPaths` without touching disk;
`plan_install` and `status` inspect disk through a `filesystems.Filesystem` adapter and change nothing.
`install` creates the missing folders, adds them to `record` and then calls a `seeding.Seeder`.
`record` reads and atomically writes `.lychd-install.toml`, which lists the paths LychD created.
"""

from lychd.system.layout.schemas import (
    DeleteScope,
    InstallPathOutcome,
    InstallReport,
    LayoutReport,
    PathInspection,
    PathResult,
    PathSpec,
    StatusPathState,
    Storage,
    UninstallPathOutcome,
)
from lychd.system.layout.service import LayoutService

__all__ = [
    "DeleteScope",
    "InstallPathOutcome",
    "InstallReport",
    "LayoutReport",
    "LayoutService",
    "PathInspection",
    "PathResult",
    "PathSpec",
    "StatusPathState",
    "Storage",
    "UninstallPathOutcome",
]
