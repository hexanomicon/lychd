"""Write the starter Codex files that the operator edits before lychd bind.

seed_codex is the entry point. lychd install calls it and may call it again at any time.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Final

from pydantic import BaseModel

from lychd.config.runes.animation import PortalConfig, SoulstoneConfig
from lychd.config.settings import SettingsDocument
from lychd.config.toml import render_template
from lychd.system.constants import PATH_LYCHD_TOML, PATH_PORTALS_DIR, PATH_SOULSTONES_DIR

# The example runes lack required values. The loader reads only *.toml, so they stay inactive until renamed.
SEEDS: Final[dict[Path, type[BaseModel]]] = {
    PATH_LYCHD_TOML: SettingsDocument,
    PATH_SOULSTONES_DIR / "soulstone.toml.example": SoulstoneConfig,
    PATH_PORTALS_DIR / "portal.toml.example": PortalConfig,
}
"""Schema documented by each starter file, keyed by its path under the Codex."""

# Without a profile, nothing in lychd.toml says that Vessel needs the PostgreSQL that bind runs.
SEED_VALUES: Final[Mapping[Path, Mapping[str, object]]] = {
    PATH_LYCHD_TOML: {"server": {"database": {"profile": "postgres"}}},
}
"""Settings that a starter file gives instead of commenting them out, keyed like SEEDS."""


def seed_codex(config_dir: Path) -> dict[Path, bool]:
    """Create each missing starter file and leave existing files as they are.

    Args:
        config_dir (Path): Codex directory. Missing directories are created.

    Returns:
        dict[Path, bool]: Every starter file's path, with True if this call created it.

    Raises:
        OSError: A directory or file cannot be created.
    """
    created: dict[Path, bool] = {}
    for relative, schema in SEEDS.items():
        path = config_dir / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            # Exclusive creation never overwrites an operator's edit, even in a race.
            with path.open("x", encoding="utf-8") as file:
                file.write(render_template(schema, SEED_VALUES.get(relative)))
        except FileExistsError:
            created[path] = False
        else:
            created[path] = True
    return created
