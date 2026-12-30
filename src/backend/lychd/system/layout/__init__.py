"""The folders LychD installs on a host and the scope that removes each one.

`schemas` holds the plain contracts, including `PathSpec` and `UninstallScope`.
`service.LAYOUT` lists every folder. `service.LayoutService` compares that list with the disk
through a `filesystems.Filesystem` adapter. `install.install_layout` creates what is missing.
`uninstall.plan_uninstall` checks what can be removed and `uninstall.remove_targets` removes it.
`admin.write_script` hands privileged steps to the operator.
"""

from lychd.system.layout.schemas import (
    LayoutEntry,
    LayoutReport,
    PathInspection,
    PathSpec,
    PathState,
    Root,
    Storage,
    UninstallScope,
)
from lychd.system.layout.service import LAYOUT, LayoutService

__all__ = [
    "LAYOUT",
    "LayoutEntry",
    "LayoutReport",
    "LayoutService",
    "PathInspection",
    "PathSpec",
    "PathState",
    "Root",
    "Storage",
    "UninstallScope",
]
