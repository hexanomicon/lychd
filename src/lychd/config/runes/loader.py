from pathlib import Path

from lychd.config.runes.base import RuneConfig
from lychd.config.runes.reader import read_toml
from lychd.system.paths import get_runes_dir


class ConfigLoader:
    """Load one known file into its rune schema."""

    def __init__(self, runes_dir: Path | None = None) -> None:
        """Use the platform's runes directory unless a root is supplied."""
        self.runes_dir = runes_dir if runes_dir is not None else get_runes_dir()

    def load[T: RuneConfig](self, schema: type[T], path: Path) -> T:
        return schema.model_validate(read_toml(self.runes_dir / path))
