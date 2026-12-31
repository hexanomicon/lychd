"""Resolve LychD paths for the current host without creating them."""

from pathlib import Path
from typing import NamedTuple

from platformdirs import PlatformDirs

from lychd.config.constants import APP_NAME
from lychd.system.constants import PATH_LYCHD_TOML, PATH_POLICY_TOML, PATH_RUNES_DIR


class SystemRoots(NamedTuple):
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


def get_paths() -> SystemRoots:
    """Resolve paths for the running platform without creating them.

    Absolute XDG variables take precedence on Linux and macOS. Relative ones are ignored, because they
    would tie the installation to the working directory.

    Returns:
        SystemRoots: The config, data, and cache directories for the current user. On macOS,
            config and data share the application support directory by default.

    Raises:
        RuntimeError: The user's home is required but cannot be resolved.
    """
    # On Windows, settings may roam between machines while the database and workspace stay local.
    config = PlatformDirs(APP_NAME, appauthor=False, roaming=True).user_config_path
    local = PlatformDirs(APP_NAME, appauthor=False)
    return SystemRoots(config, local.user_data_path, local.user_cache_path)


def get_config_dir() -> Path:
    """Resolve the daemon configuration directory.

    Returns:
        Path: The current user's platform-specific LychD configuration directory.

    Raises:
        RuntimeError: The user's home is required but cannot be resolved.
    """
    return get_paths().config


def get_config_path() -> Path:
    """Resolve the user settings file.

    Returns:
        Path: The path to lychd.toml in the user's configuration directory, which may not exist yet.

    Raises:
        RuntimeError: The user's home is required but cannot be resolved.
    """
    return get_paths().config_file


def get_runes_dir() -> Path:
    """Resolve the user's default rune directory.

    Returns:
        Path: The runes subdirectory of the user configuration directory, which may not exist yet.

    Raises:
        RuntimeError: The user's home is required but cannot be resolved.
    """
    return get_paths().runes_dir
