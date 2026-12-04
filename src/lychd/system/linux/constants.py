"""Default XDG base directories relative to the user's home."""

from pathlib import Path

CONFIG_HOME = Path(".config")
DATA_HOME = Path(".local", "share")
CACHE_HOME = Path(".cache")
