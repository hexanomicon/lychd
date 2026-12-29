"""Linux locations relative to the user's XDG directories."""

from pathlib import Path
from typing import Final

# Podman searches this directory under the configuration home, and its subdirectories, for user Quadlets.
QUADLET_SEARCH_DIR: Final[Path] = Path("containers") / "systemd"
