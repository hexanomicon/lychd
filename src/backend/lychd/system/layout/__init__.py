"""The folders LychD installs on a host and the scope that removes each one.

`schemas` holds the plain contracts: `PathSpec`, `Storage`, `DeleteScope` and the per-command outcomes.
`service.LayoutService.desired` lists the full layout for resolved `SystemPaths` without touching disk.
"""

from lychd.system.layout.schemas import (
    DeleteScope,
    InstallPathOutcome,
    PathSpec,
    StatusPathState,
    Storage,
    UninstallPathOutcome,
)
from lychd.system.layout.service import LayoutService

__all__ = [
    "DeleteScope",
    "InstallPathOutcome",
    "LayoutService",
    "PathSpec",
    "StatusPathState",
    "Storage",
    "UninstallPathOutcome",
]
