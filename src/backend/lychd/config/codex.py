"""Read lychd.toml and every rune under the Codex as one validated configuration.

load_codex is the entry point. It reports every invalid file at once, then checks values that must
be unique across all files, such as host ports.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ValidationError

from lychd.config.runes.animation import PortalConfig, SoulstoneConfig
from lychd.config.runes.base import RuneConfig
from lychd.config.settings import SettingsDocument
from lychd.config.unique import validate_unique_fields
from lychd.system.constants import (
    PATH_LYCHD_TOML,
    PATH_PORTAL_RUNES_DIR,
    PATH_RUNES_DIR,
    PATH_SOULSTONE_RUNES_DIR,
)

RUNE_SCHEMAS: Final[dict[Path, type[RuneConfig]]] = {
    PATH_SOULSTONE_RUNES_DIR: SoulstoneConfig,
    PATH_PORTAL_RUNES_DIR: PortalConfig,
}
"""Rune schema for each directory under runes/. Each `*.toml` file in a directory holds one rune."""


class CodexError(ValueError):
    """One or more files in the Codex are invalid.

    Attributes:
        problems (list[str]): One message per problem, each naming the file and setting.
    """

    def __init__(self, problems: list[str]) -> None:
        """Collect the problems found while loading.

        Args:
            problems (list[str]): Messages naming the file and setting at fault.
        """
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Codex:
    """Validated settings and runes from one configuration directory.

    Attributes:
        settings (SettingsDocument): Contents of lychd.toml, or defaults when the file is absent.
        runes (dict[str, RuneConfig]): Runes keyed by their path under the Codex, such as
            `runes/animator/soulstones/qwen.toml`, in sorted order.
    """

    settings: SettingsDocument
    runes: dict[str, RuneConfig]

    def runes_of[T: RuneConfig](self, schema: type[T]) -> list[T]:
        """Select the runes of one kind.

        Args:
            schema (type[T]): Rune class to select, such as SoulstoneConfig.

        Returns:
            list[T]: Matching runes in path order.
        """
        return [rune for rune in self.runes.values() if isinstance(rune, schema)]


def load_codex(config_dir: Path) -> Codex:
    """Read and validate lychd.toml and all runes in a configuration directory.

    Environment overrides are ignored: the result describes what the files declare.

    Args:
        config_dir (Path): Codex directory containing lychd.toml and runes/.

    Returns:
        Codex: The validated settings and runes.

    Raises:
        CodexError: A file cannot be read or parsed, fails validation, sits outside a known rune
            directory, or reserves a value another file already uses.
        OSError: The runes directory exists but cannot be listed.
    """
    problems: list[str] = []
    settings_path = config_dir / PATH_LYCHD_TOML
    settings = SettingsDocument()
    if settings_path.is_file():
        settings = _load(settings_path, SettingsDocument, PATH_LYCHD_TOML.as_posix(), problems) or settings

    runes: dict[str, RuneConfig] = {}
    runes_dir = config_dir / PATH_RUNES_DIR
    files = sorted(runes_dir.rglob("*.toml")) if runes_dir.is_dir() else []
    for path in files:
        relative = path.relative_to(runes_dir)
        source = (PATH_RUNES_DIR / relative).as_posix()
        schema = RUNE_SCHEMAS.get(relative.parent)
        if schema is None:
            known = ", ".join(sorted((PATH_RUNES_DIR / kind).as_posix() + "/" for kind in RUNE_SCHEMAS))
            problems.append(f"{source}: not in a rune directory. Move it into one of {known}")
        elif (rune := _load(path, schema, source, problems)) is not None:
            runes[source] = rune

    if not problems:
        try:
            validate_unique_fields({PATH_LYCHD_TOML.as_posix(): settings, **runes})
        except ValueError as error:
            problems.extend(str(error).splitlines())
    if problems:
        raise CodexError(problems)
    return Codex(settings, runes)


def _load[T: BaseModel](path: Path, schema: type[T], source: str, problems: list[str]) -> T | None:
    """Parse and validate one TOML file, recording problems instead of raising.

    Args:
        path (Path): File to read.
        schema (type[T]): Model that the whole document must validate as.
        source (str): Name used in messages, relative to the Codex.
        problems (list[str]): Receives one message per problem found.

    Returns:
        T | None: The validated model, or None if the file has a problem.
    """
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        return schema.model_validate(data)
    except OSError as error:
        problems.append(f"{source}: cannot be read: {error.strerror or error}")
    except UnicodeDecodeError:
        problems.append(f"{source}: is not UTF-8 text")
    except tomllib.TOMLDecodeError as error:
        problems.append(f"{source}: invalid TOML: {error}")
    except ValidationError as error:
        for detail in error.errors(include_url=False, include_input=False):
            location = ".".join(str(part) for part in detail["loc"]) or "(document)"
            problems.append(f"{source}: {location}: {detail['msg']}")
    return None
