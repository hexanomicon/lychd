"""Resolve the final Windows path from the same open handle used to read a Nexus preview."""

import sys
from pathlib import Path


def opened_path(fd: int) -> Path:
    """Resolve junctions and symlinks using the open Windows handle.

    Args:
        fd (int): File descriptor returned by the Windows C runtime.

    Returns:
        Path: Final normalized DOS or UNC path reported by the kernel.

    Raises:
        OSError: The kernel cannot identify the opened file.
    """
    if sys.platform != "win32":
        raise OSError
    import ctypes
    import msvcrt
    from ctypes import wintypes

    get_path = ctypes.WinDLL("kernel32", use_last_error=True).GetFinalPathNameByHandleW
    get_path.argtypes = [wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD]
    get_path.restype = wintypes.DWORD
    buffer = ctypes.create_unicode_buffer(32768)  # Maximum extended-length Windows path.
    length = get_path(msvcrt.get_osfhandle(fd), buffer, len(buffer), 0)
    if not 0 < length < len(buffer):
        raise ctypes.WinError(ctypes.get_last_error())
    path = buffer.value
    if path.startswith("\\\\?\\UNC\\"):
        return Path("\\\\" + path[8:])
    return Path(path.removeprefix("\\\\?\\"))
