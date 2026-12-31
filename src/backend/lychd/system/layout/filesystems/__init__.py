"""Disk access for the layout, with one adapter per platform.

`base.Filesystem` is the protocol `LayoutService` depends on. `generic.GenericFilesystem` works on
every platform. `linux.LinuxFilesystem` adds filesystem types and Btrfs. `default_filesystem` picks one.
"""

import sys

from lychd.system.layout.filesystems.base import Filesystem
from lychd.system.layout.filesystems.generic import GenericFilesystem
from lychd.system.layout.filesystems.linux import LinuxFilesystem


def default_filesystem() -> Filesystem:
    """Choose the adapter for the running platform.

    Returns:
        Filesystem: The Linux adapter on Linux, otherwise the portable one.
    """
    return LinuxFilesystem() if sys.platform == "linux" else GenericFilesystem()


__all__ = ["Filesystem", "GenericFilesystem", "LinuxFilesystem", "default_filesystem"]
