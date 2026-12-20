"""The folders LychD installs on a host and the scope that removes each one.

`schemas` holds the plain contracts: `PathSpec`, `Storage`, `DeleteScope` and the per-command outcomes.
`service.LayoutService.desired` lists the full layout for resolved `SystemPaths` without touching disk;
`plan_install` and `status` inspect disk through a `filesystems.Filesystem` adapter and change nothing.
`record` reads and atomically writes `.lychd-install.toml`, which lists the paths LychD created.
"""

from lychd.system.layout.schemas import (
    DeleteScope,
    InstallPathOutcome,
    LayoutReport,
    PathInspection,
    PathSpec,
    StatusPathState,
    Storage,
    UninstallPathOutcome,
)
from lychd.system.layout.service import LayoutService

__all__ = [
    "DeleteScope",
    "InstallPathOutcome",
    "LayoutReport",
    "LayoutService",
    "PathInspection",
    "PathSpec",
    "StatusPathState",
    "Storage",
    "UninstallPathOutcome",
]
