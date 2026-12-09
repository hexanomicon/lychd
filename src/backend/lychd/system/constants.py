"""Fixed paths under LychD's application directories on every platform."""

from pathlib import Path
from typing import Final

PATH_LYCHD_TOML: Final[Path] = Path("lychd.toml")
PATH_RUNES_DIR: Final[Path] = Path("runes")
