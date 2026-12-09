"""Edit the shared-folder lists in `lychd.toml`: `add_entry` and `remove_entry`.

Only the `[lychd]` keys `library_sources` and `work_sources` are edited. The file keeps its
comments, layout and other settings, because tomlkit edits the document in place. Each write goes
to a temporary file in the same folder and replaces `lychd.toml` in one step, so a crash never
leaves a half-written file. Entries are compared by their resolved location, so `~/Documents` and
`/home/me/Documents` count as the same folder.
"""

import os
import stat
import tempfile
from collections.abc import MutableMapping
from pathlib import Path
from typing import Literal, cast

import tomlkit
import tomlkit.exceptions
from tomlkit.items import Array, Table

type SourceKey = Literal["library_sources", "work_sources"]

_SECTION = "lychd"


class SettingsFileError(ValueError):
    """`lychd.toml` cannot be edited: it is not valid TOML, or the lists have the wrong shape."""


def _same_location(entry: str, path: Path) -> bool:
    """Check whether a stored entry names the given location.

    Args:
        entry: A path as written in `lychd.toml`, possibly starting with `~`.
        path: A resolved absolute path.

    Returns:
        True if the entry resolves to the same location.
    """
    return Path(entry).expanduser().resolve() == path


def display_entry(path: Path) -> str:
    """Write a path the way it is stored: `~/…` under the home folder, otherwise absolute.

    Args:
        path: A resolved absolute path.

    Returns:
        The text to store in `lychd.toml`.
    """
    home = Path.home().resolve()
    if path.is_relative_to(home) and path != home:
        return f"~/{path.relative_to(home).as_posix()}"
    return str(path)


def _load(config_file: Path) -> tomlkit.TOMLDocument:
    """Read `lychd.toml`, or start an empty document if it does not exist.

    Args:
        config_file: The settings file.

    Returns:
        The parsed document.

    Raises:
        SettingsFileError: The file is not valid TOML.
    """
    if not config_file.exists():
        return tomlkit.document()
    try:
        return tomlkit.parse(config_file.read_text(encoding="utf-8"))
    except tomlkit.exceptions.ParseError as error:
        msg = f"{config_file} is not valid TOML: {error}"
        raise SettingsFileError(msg) from error


def _entries(document: tomlkit.TOMLDocument, key: SourceKey) -> list[object]:
    """Find or create the list under `[lychd]`.

    tomlkit's tables and arrays are untyped, so they are narrowed with `isinstance` and then used
    as a typed mapping and list.

    Args:
        document: The parsed settings.
        key: Which list to return.

    Returns:
        The list, attached to the document so edits are saved.

    Raises:
        SettingsFileError: `[lychd]` or the key holds something other than a table or a list.
    """
    root = cast("MutableMapping[str, object]", document)
    section = root.get(_SECTION)
    if section is None:
        section = tomlkit.table()
        root[_SECTION] = section
    if not isinstance(section, Table):
        msg = f"[{_SECTION}] in lychd.toml must be a table"
        raise SettingsFileError(msg)
    table = cast("MutableMapping[str, object]", section)
    entries = table.get(key)
    if entries is None:
        entries = tomlkit.array()
        table[key] = entries
    if not isinstance(entries, Array):
        msg = f"{_SECTION}.{key} in lychd.toml must be a list"
        raise SettingsFileError(msg)
    return cast("list[object]", entries)


def _existing(document: tomlkit.TOMLDocument, key: SourceKey) -> list[object] | None:
    """Find the list under `[lychd]` without creating it.

    Args:
        document: The parsed settings.
        key: Which list to return.

    Returns:
        The list, or None if `[lychd]` or the key is missing.

    Raises:
        SettingsFileError: `[lychd]` or the key holds something other than a table or a list.
    """
    section = cast("MutableMapping[str, object]", document).get(_SECTION)
    if section is None or (
        isinstance(section, Table) and cast("MutableMapping[str, object]", section).get(key) is None
    ):
        return None
    return _entries(document, key)


def _save(config_file: Path, document: tomlkit.TOMLDocument) -> None:
    """Replace `lychd.toml` in one step, keeping its permissions.

    Args:
        config_file: The settings file.
        document: The edited settings.
    """
    config_file.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(config_file.stat().st_mode) if config_file.exists() else 0o600
    fd, temporary = tempfile.mkstemp(dir=config_file.parent, prefix=".lychd-", suffix=".toml")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write(tomlkit.dumps(document))
        Path(temporary).chmod(mode)
        Path(temporary).replace(config_file)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _remove_from(entries: list[object], path: Path) -> bool:
    """Remove every entry that names `path`.

    Args:
        entries: A shared-folder list.
        path: A resolved absolute path.

    Returns:
        True if anything was removed.
    """
    matches = [index for index, entry in enumerate(entries) if _same_location(str(entry), path)]
    for index in reversed(matches):
        del entries[index]
    return bool(matches)


def add_entry(config_file: Path, key: SourceKey, path: Path) -> str:
    """Add a folder or file to one list, and take it out of the other.

    Adding a read-write folder that is listed read-only moves it, so one call switches the mode.
    Adding an entry that is already there changes nothing.

    Args:
        config_file: The settings file. Created if missing.
        key: `library_sources` (read-only) or `work_sources` (read-write).
        path: A resolved absolute path.

    Returns:
        The entry as stored.

    Raises:
        SettingsFileError: `lychd.toml` is not valid TOML, or the lists have the wrong shape.
    """
    document = _load(config_file)
    other: SourceKey = "work_sources" if key == "library_sources" else "library_sources"
    if (other_entries := _existing(document, other)) is not None:
        _remove_from(other_entries, path)
    entries = _entries(document, key)
    entry = display_entry(path)
    if not any(_same_location(str(existing), path) for existing in entries):
        entries.append(entry)
    _save(config_file, document)
    return entry


def remove_entry(config_file: Path, path: Path) -> bool:
    """Remove a folder or file from both lists.

    Args:
        config_file: The settings file.
        path: A resolved absolute path.

    Returns:
        True if an entry was removed; False if neither list named the path.

    Raises:
        SettingsFileError: `lychd.toml` is not valid TOML, or the lists have the wrong shape.
    """
    if not config_file.exists():
        return False
    document = _load(config_file)
    keys: tuple[SourceKey, ...] = ("library_sources", "work_sources")
    lists = [entries for key in keys if (entries := _existing(document, key)) is not None]
    removed = [_remove_from(entries, path) for entries in lists]
    if any(removed):
        _save(config_file, document)
    return any(removed)
