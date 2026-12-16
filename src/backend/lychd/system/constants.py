"""Fixed paths under LychD's application directories on every platform."""

from pathlib import Path
from typing import Final

PATH_LYCHD_TOML: Final[Path] = Path("lychd.toml")
PATH_RUNES_DIR: Final[Path] = Path("runes")

# Rune directories, relative to the runes directory.
PATH_ANIMATOR_RUNES_DIR: Final[Path] = Path("animators")
PATH_SOULSTONE_RUNES_DIR: Final[Path] = PATH_ANIMATOR_RUNES_DIR / "soulstones"
PATH_PORTAL_RUNES_DIR: Final[Path] = PATH_ANIMATOR_RUNES_DIR / "portals"

# Database files, relative to the data directory. Native and containerized PostgreSQL share it.
PATH_POSTGRES_DATA_DIR: Final[Path] = Path("postgres") / "data"
