"""Fixed paths under LychD's application directories on every platform.

Each path is relative to the Codex, Crypt or cache root that `get_paths()` resolves, and each child is built from its parent.
"""

from pathlib import Path
from typing import Final

# Codex
PATH_LYCHD_TOML: Final[Path] = Path("lychd.toml")
PATH_RUNES_DIR: Final[Path] = Path("runes")
PATH_ANIMATORS_DIR: Final[Path] = PATH_RUNES_DIR / "animators"
PATH_SOULSTONES_DIR: Final[Path] = PATH_ANIMATORS_DIR / "soulstones"
PATH_PORTALS_DIR: Final[Path] = PATH_ANIMATORS_DIR / "portals"

# Crypt
PATH_REACTOR_DIR: Final[Path] = Path("reactor")
PATH_POLICY_TOML: Final[Path] = PATH_REACTOR_DIR / "policy.toml"
PATH_CORE_DIR: Final[Path] = Path("core")
PATH_COMPOSITIONS_DIR: Final[Path] = Path("compositions")
PATH_LAB_DIR: Final[Path] = Path("lab")
PATH_POSTGRES_DIR: Final[Path] = Path("postgres")
PATH_POSTGRES_DATA_DIR: Final[Path] = PATH_POSTGRES_DIR / "data"
PATH_POSTGRES_SNAPSHOTS_DIR: Final[Path] = PATH_POSTGRES_DIR / "snapshots"
