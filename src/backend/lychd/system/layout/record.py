"""Read and atomically write `.lychd-install.toml`, the list of paths LychD created.

Disk inspection is the truth for current state; the record only proves ownership, so uninstall
removes nothing that is not listed here.
"""

import json
import tomllib
from collections.abc import Iterable
from pathlib import Path

from lychd.config.toml import staged_toml
from lychd.system.layout.schemas import DeleteScope, RecordEntry, Storage


class RecordError(ValueError):
    """The install record exists but cannot be read; it is left untouched."""


def read_record(path: Path) -> tuple[RecordEntry, ...]:
    """Read the install record.

    Args:
        path (Path): Location of `.lychd-install.toml`.

    Returns:
        tuple[RecordEntry, ...]: The recorded entries, or none when the file does not exist.

    Raises:
        RecordError: The file is not a valid install record.
        OSError: The file exists but cannot be read.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return ()
    try:
        return tuple(
            RecordEntry(
                path=Path(entry["path"]),
                storage=Storage(entry["storage"]),
                scope=DeleteScope(entry["scope"]),
                device=int(entry["device"]),
                inode=int(entry["inode"]),
                created_by=str(entry["created_by"]),
            )
            for entry in tomllib.loads(text).get("entries", [])
        )
    except (tomllib.TOMLDecodeError, KeyError, TypeError, ValueError) as error:
        msg = f"The install record {path} is damaged ({error}). Move it aside to continue; LychD then owns nothing."
        raise RecordError(msg) from error


def add_to_record(path: Path, entries: Iterable[RecordEntry]) -> None:
    """Add entries to the install record, replacing any earlier entry for the same path.

    The file is published atomically and readable only by its owner.

    Args:
        path (Path): Location of `.lychd-install.toml`; missing parents are created.
        entries (Iterable[RecordEntry]): Paths created by this run.

    Raises:
        RecordError: The existing record cannot be read, so it is not overwritten.
        OSError: The record cannot be written.
    """
    merged = {entry.path: entry for entry in (*read_record(path), *entries)}
    lines = ["# Paths LychD created. Uninstall removes only paths listed here. Do not edit.", ""]
    for entry in merged.values():
        lines += [
            "[[entries]]",
            # A JSON string is a valid TOML basic string, escapes included.
            f"path = {json.dumps(str(entry.path), ensure_ascii=False)}",
            f'storage = "{entry.storage}"',
            f'scope = "{entry.scope}"',
            f"device = {entry.device}",
            f"inode = {entry.inode}",
            f"created_by = {json.dumps(entry.created_by)}",
            "",
        ]
    # staged_toml stages through NamedTemporaryFile, which creates the file with mode 0600.
    with staged_toml(path, "\n".join(lines)):
        pass
