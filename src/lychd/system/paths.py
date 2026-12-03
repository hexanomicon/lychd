"""Resolve LychD paths for the current host without creating them."""

import os
import sys
from pathlib import Path
from typing import NamedTuple

from lychd.config.constants import APP_NAME, CONFIG_FILENAME, RUNES_DIRNAME
from lychd.system.linux import constants as linux
from lychd.system.macos import constants as macos
from lychd.system.windows import constants as windows


class SystemPaths(NamedTuple):
    """Application-specific directories for one user."""

    config: Path
    data: Path
    cache: Path


def _base_dir(variable: str, fallback: Path) -> Path:
    value = os.environ.get(variable)
    if value and Path(value).is_absolute():
        return Path(value)
    return Path.home() / fallback


def get_paths() -> SystemPaths:
    """Return config, data and cache paths for the running platform."""
    if sys.platform == "linux":
        return SystemPaths(
            _base_dir("XDG_CONFIG_HOME", linux.CONFIG_HOME) / APP_NAME,
            _base_dir("XDG_DATA_HOME", linux.DATA_HOME) / APP_NAME,
            _base_dir("XDG_CACHE_HOME", linux.CACHE_HOME) / APP_NAME,
        )
    if sys.platform == "darwin":
        home = Path.home()
        support = home / macos.APPLICATION_SUPPORT / APP_NAME
        return SystemPaths(support, support, home / macos.CACHES / APP_NAME)
    if sys.platform == "win32":
        roaming = _base_dir("APPDATA", windows.ROAMING_APP_DATA) / APP_NAME
        local = _base_dir("LOCALAPPDATA", windows.LOCAL_APP_DATA) / APP_NAME
        return SystemPaths(roaming, local, local / "Cache")
    msg = f"Unsupported platform: {sys.platform}"
    raise NotImplementedError(msg)


def get_config_dir() -> Path:
    """Return this user's daemon configuration directory."""
    return get_paths().config


def get_config_path() -> Path:
    return get_config_dir() / CONFIG_FILENAME


def get_runes_dir() -> Path:
    return get_config_dir() / RUNES_DIRNAME
