"""Read lychd.toml and every rune under the Codex as one validated configuration.

load_codex is the entry point. read_codex returns the problems instead of raising, so lychd bind can
report them together with later checks. Files that fail validation do not hide collisions among the
others. A rune in a folder named after another rune inherits that rune's settings.
"""

import tomllib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Final, cast

from pydantic import BaseModel, ValidationError

from lychd.config.runes.animation import PortalConfig, SoulstoneConfig
from lychd.config.runes.base import RuneConfig
from lychd.config.settings import SettingsDocument
from lychd.config.unique import validate_unique_fields
from lychd.system.constants import (
    PATH_LYCHD_TOML,
    PATH_PORTALS_DIR,
    PATH_RUNES_DIR,
    PATH_SOULSTONES_DIR,
)

RUNE_SCHEMAS: Final[dict[Path, type[RuneConfig]]] = {
    PATH_SOULSTONES_DIR: SoulstoneConfig,
    PATH_PORTALS_DIR: PortalConfig,
}
"""Rune schema for each rune directory, relative to the Codex, which also covers the folders nested in it."""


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
            `runes/animators/soulstones/qwen.toml`, in sorted order.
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
        CodexError: Any problem reported by read_codex.
    """
    codex, problems = read_codex(config_dir)
    if problems:
        raise CodexError(problems)
    return codex


def read_codex(config_dir: Path) -> tuple[Codex, list[str]]:
    """Read everything that validates in a configuration directory and list what does not.

    Args:
        config_dir (Path): Codex directory containing lychd.toml and runes/.

    Returns:
        tuple[Codex, list[str]]: The valid documents, with default settings in place of an invalid
            lychd.toml, and one message per problem: a file that cannot be read, parsed or validated,
            a directory that cannot be listed, a misplaced rune, or a host port or Animator name used twice among the valid files.
    """
    problems: list[str] = []
    settings = read_document(config_dir / PATH_LYCHD_TOML, SettingsDocument, PATH_LYCHD_TOML.as_posix(), problems)

    runes = _read_runes(config_dir / PATH_RUNES_DIR, problems)
    try:
        validate_unique_fields(runes)
    except ValueError as error:
        problems.extend(str(error).splitlines())
    problems.extend(_port_conflicts(settings, runes))
    return Codex(settings or SettingsDocument(), runes), problems


def read_document[T: BaseModel](path: Path, schema: type[T], source: str, problems: list[str]) -> T | None:
    """Read one TOML file whose settings all have defaults.

    Args:
        path (Path): File to read, which may not exist.
        schema (type[T]): Model that the document must validate as.
        source (str): Name used in messages, such as the path relative to the Codex.
        problems (list[str]): Receives one message per problem found.

    Returns:
        T | None: The validated model, with defaults when the file is absent, or None if it has a problem.
    """
    if _is_absent(path):
        return schema()
    data = _parse(path, source, problems)
    return None if data is None else _validate(data, schema, source, problems)


def _read_runes(runes_dir: Path, problems: list[str]) -> dict[str, RuneConfig]:
    """Read every rune, merging each nested rune over its parent.

    Args:
        runes_dir (Path): Directory that holds the rune directories, which may not exist.
        problems (list[str]): Receives one message per problem found.

    Returns:
        dict[str, RuneConfig]: Valid runes keyed by their path under the Codex, in path order.
    """
    runes: dict[str, RuneConfig] = {}
    # Merged values by file. A parent has a shorter path than its children, so it comes first.
    merged: dict[Path, dict[str, object] | None] = {}
    for path in sorted(_rune_files(runes_dir, problems), key=lambda item: (len(item.parts), item)):
        relative = PATH_RUNES_DIR / path.relative_to(runes_dir)
        source = relative.as_posix()
        kind = next((kind for kind in RUNE_SCHEMAS if kind in relative.parents), None)
        if kind is None:
            known = ", ".join(sorted(kind.as_posix() + "/" for kind in RUNE_SCHEMAS))
            problems.append(f"{source}: not in a rune directory. Move it into one of {known}")
            continue
        data = _parse(path, source, problems)
        if data is not None and relative.parent != kind:
            parent = relative.parent.with_name(relative.parent.name + ".toml")
            if parent not in merged:
                problems.append(f"{source}: its parent rune {parent.as_posix()} does not exist")
                data = None
            elif (inherited := merged[parent]) is None:
                problems.append(f"{source}: not checked, because its parent rune cannot be read")
                data = None
            else:
                # Each rune names one component, so a child always declares its own name.
                data = {key: value for key, value in inherited.items() if key != "name"} | data
        merged[relative] = data
        if data is not None and (rune := _validate(data, RUNE_SCHEMAS[kind], source, problems)) is not None:
            runes[source] = rune
    return dict(sorted(runes.items()))


def _is_absent(path: Path) -> bool:
    """Tell a missing path from one that exists but cannot be used.

    Treating the second as missing would make bind drop the services it declares.

    Args:
        path (Path): File or directory to look for.

    Returns:
        bool: True only if nothing has this name. A broken symbolic link or a denied lookup is False.
    """
    try:
        path.lstat()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    return False


def _rune_files(runes_dir: Path, problems: list[str]) -> list[Path]:
    """Find every rune file, recording each directory that would hide some.

    Args:
        runes_dir (Path): Directory that holds the rune directories, which may not exist.
        problems (list[str]): Receives a message per directory that cannot be listed or is a symbolic link.

    Returns:
        list[Path]: TOML files in no particular order.
    """
    if _is_absent(runes_dir):
        return []

    errors: list[OSError] = []
    files: list[Path] = []
    for directory, _, names in runes_dir.walk(on_error=errors.append):
        for path in (directory / name for name in names):
            if path.suffix == ".toml":
                files.append(path)
            # Following links could loop, and skipping one silently would drop its runes.
            elif path.is_symlink() and path.is_dir():
                source = (PATH_RUNES_DIR / path.relative_to(runes_dir)).as_posix()
                problems.append(f"{source}: is a symbolic link to a directory. Link the rune files instead.")
    for error in errors:
        source = (PATH_RUNES_DIR / Path(error.filename).relative_to(runes_dir)).as_posix()
        problems.append(f"{source}: cannot be listed: {error.strerror or error}")
    return files


def _port_conflicts(settings: SettingsDocument | None, runes: dict[str, RuneConfig]) -> list[str]:
    """Find host ports that more than one local listener would open.

    A container's internal port opens nothing on the host. The Vite
    port counts only in development mode.

    Args:
        settings (SettingsDocument | None): Valid settings, or None if lychd.toml has a problem.
        runes (dict[str, RuneConfig]): Valid runes keyed by source.

    Returns:
        list[str]: One message per contested port, naming each setting.
    """
    owners: defaultdict[int, list[str]] = defaultdict(list)
    if settings is not None:
        owners[settings.server.port].append("lychd.toml: server.port")
        owners[settings.server.database.port].append("lychd.toml: server.database.port")
        if settings.vite.dev_mode:
            owners[settings.vite.port].append("lychd.toml: vite.port")
    for source, rune in runes.items():
        if isinstance(rune, SoulstoneConfig) and rune.port is not None:
            owners[rune.port].append(f"{source}: port")
    return [f"Host port {port} is used by {', '.join(users)}" for port, users in owners.items() if len(users) > 1]


def _parse(path: Path, source: str, problems: list[str]) -> dict[str, object] | None:
    """Parse one TOML file, recording problems instead of raising.

    Args:
        path (Path): File to read.
        source (str): Name used in messages, such as the path relative to the Codex.
        problems (list[str]): Receives a message if the file cannot be read or parsed.

    Returns:
        dict[str, object] | None: The document's values, or None if the file has a problem.
    """
    try:
        return cast("dict[str, object]", tomllib.loads(path.read_text(encoding="utf-8")))
    except OSError as error:
        problems.append(f"{source}: cannot be read: {error.strerror or error}")
    except UnicodeDecodeError:
        problems.append(f"{source}: is not UTF-8 text")
    except tomllib.TOMLDecodeError as error:
        problems.append(f"{source}: invalid TOML: {error}")
    return None


def _validate[T: BaseModel](data: dict[str, object], schema: type[T], source: str, problems: list[str]) -> T | None:
    """Validate parsed values, recording problems instead of raising.

    Args:
        data (dict[str, object]): Values of the whole document, including inherited ones.
        schema (type[T]): Model that the document must validate as.
        source (str): Name used in messages, such as the path relative to the Codex.
        problems (list[str]): Receives one message per invalid setting.

    Returns:
        T | None: The validated model, or None if a setting is invalid.
    """
    try:
        return schema.model_validate(data)
    except ValidationError as error:
        for detail in error.errors(include_url=False, include_input=False):
            location = ".".join(str(part) for part in detail["loc"]) or "(document)"
            problems.append(f"{source}: {location}: {detail['msg']}")
    return None
