"""Default XDG base directories relative to the user's home."""

from pathlib import Path
from typing import Final

CONFIG_HOME = Path(".config")
DATA_HOME = Path(".local", "share")
CACHE_HOME = Path(".cache")

# Podman searches this directory under the configuration home, and its subdirectories, for user Quadlets.
QUADLET_SEARCH_DIR: Final[Path] = Path("containers") / "systemd"
