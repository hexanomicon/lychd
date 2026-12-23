"""Resolve LychD paths for the current host without creating them."""

import os
import sys
from pathlib import Path
from typing import NamedTuple

from lychd.config.constants import APP_NAME
from lychd.system.constants import PATH_LYCHD_TOML, PATH_POLICY_TOML, PATH_RUNES_DIR
from lychd.system.linux import constants as linux
from lychd.system.macos import constants as macos
from lychd.system.windows import constants as windows


class SystemPaths(NamedTuple):
    """Application-specific directories for one user.

    Attributes:
        config (Path): Directory for settings and runes.
        data (Path): Directory for persistent application data.
        cache (Path): Directory for application cache files.
    """

    config: Path
    data: Path
    cache: Path

    @property
    def config_file(self) -> Path:
        """Locate the TOML file under the resolved configuration root.

        Returns:
            Path: The settings file path, which may not exist yet.
        """
        return self.config / PATH_LYCHD_TOML

    @property
    def runes_dir(self) -> Path:
        """Locate the runes directory under the resolved configuration root.

        Returns:
            Path: The runes directory path, which may not exist yet.
        """
        return self.config / PATH_RUNES_DIR

    @property
    def policy_file(self) -> Path:
        """Locate the operator's approvals, outside the Codex that Vessel can see.

        Returns:
            Path: The policy file path, which may not exist yet.
        """
        return self.data / PATH_POLICY_TOML


def _base_dir(variable: str, fallback: Path) -> Path:
    """Resolve an absolute environment override or a home-relative default.

    Args:
        variable (str): Environment variable that can override the default with an absolute path.
        fallback (Path): Default path relative to the user's home.

    Returns:
        Path: The absolute override, or the user's home joined with the fallback.

    Raises:
        RuntimeError: No absolute override is set and the user's home cannot be resolved.
    """
    value = os.environ.get(variable)
    # A relative override would tie the installation to the working directory.
    if value and Path(value).is_absolute():
        return Path(value)
    return Path.home() / fallback


def get_paths() -> SystemPaths:
    """Resolve paths for the running platform without creating them.

    Returns:
        SystemPaths: The config, data, and cache directories for the current user. On macOS,
            config and data share the application support directory.

    Raises:
        NotImplementedError: The current operating system is unsupported.
        RuntimeError: The user's home is required but cannot be resolved.
    """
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
        return SystemPaths(roaming, local, local / windows.CACHE_DIR)
    msg = f"Unsupported platform: {sys.platform}"
    raise NotImplementedError(msg)


def get_config_dir() -> Path:
    """Resolve the daemon configuration directory.

    Returns:
        Path: The current user's platform-specific LychD configuration directory.

    Raises:
        NotImplementedError: The current operating system is unsupported.
        RuntimeError: The user's home is required but cannot be resolved.
    """
    return get_paths().config


def get_config_path() -> Path:
    """Resolve the user settings file.

    Returns:
        Path: The path to lychd.toml in the user's configuration directory, which may not exist yet.

    Raises:
        NotImplementedError: The current operating system is unsupported.
        RuntimeError: The user's home is required but cannot be resolved.
    """
    return get_paths().config_file


def get_runes_dir() -> Path:
    """Resolve the user's default rune directory.

    Returns:
        Path: The runes subdirectory of the user configuration directory, which may not exist yet.

    Raises:
        NotImplementedError: The current operating system is unsupported.
        RuntimeError: The user's home is required but cannot be resolved.
    """
    return get_paths().runes_dir
