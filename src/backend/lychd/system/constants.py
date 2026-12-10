"""Fixed paths under LychD's application directories on every platform."""

from pathlib import Path
from typing import Final

PATH_LYCHD_TOML: Final[Path] = Path("lychd.toml")
PATH_RUNES_DIR: Final[Path] = Path("runes")

# Rune directories, relative to the runes directory.
PATH_ANIMATOR_RUNES_DIR: Final[Path] = Path("animator")
PATH_SOULSTONE_RUNES_DIR: Final[Path] = PATH_ANIMATOR_RUNES_DIR / "soulstones"
PATH_PORTAL_RUNES_DIR: Final[Path] = PATH_ANIMATOR_RUNES_DIR / "portals"

# Rebuildable artifacts, relative to the cache directory.
PATH_ASSEMBLY_DIR: Final[Path] = Path("assembly")
PATH_QUADLET_DIR: Final[Path] = PATH_ASSEMBLY_DIR / "quadlet"
