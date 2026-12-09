"""List a folder for the operator's folder picker: `list_folder`.

Only names and kinds are listed; no file is opened. This serves the Nexus Paths page, where the
operator chooses what to share. The agent has no route to it.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

type EntryKind = Literal["folder", "file"]


@dataclass(frozen=True, slots=True)
class FolderEntry:
    """One item in a folder.

    Attributes:
        name: The item's name.
        path: Its absolute path.
        kind: `folder` (including a symlink to one) or `file`.
    """

    name: str
    path: Path
    kind: EntryKind


@dataclass(frozen=True, slots=True)
class FolderListing:
    """The contents of one folder.

    Attributes:
        path: The resolved folder.
        parent: The folder above it, or None at the top of the disk.
        entries: Folders first, then files, each sorted by name.
        truncated: True if the folder holds more entries than were listed.
    """

    path: Path
    parent: Path | None
    entries: tuple[FolderEntry, ...]
    truncated: bool


def list_folder(raw: str | Path, *, show_hidden: bool = False, limit: int = 500) -> FolderListing:
    """List the folders and files in a folder.

    Broken symlinks and other special entries are skipped.

    Args:
        raw: The folder, absolute or starting with `~`.
        show_hidden: Include names starting with a dot.
        limit: List at most this many entries.

    Returns:
        The folder's contents, folders first.

    Raises:
        FileNotFoundError: Nothing exists at the path.
        NotADirectoryError: The path is a file.
        PermissionError: The folder cannot be read.
    """
    path = Path(raw).expanduser().resolve()
    if not path.exists():
        raise FileNotFoundError(str(path))
    if not path.is_dir():
        raise NotADirectoryError(str(path))

    entries: list[FolderEntry] = []
    with os.scandir(path) as items:
        for item in items:
            if not show_hidden and item.name.startswith("."):
                continue
            if item.is_dir():
                entries.append(FolderEntry(item.name, Path(item.path), "folder"))
            elif item.is_file():
                entries.append(FolderEntry(item.name, Path(item.path), "file"))
    entries.sort(key=lambda entry: (entry.kind != "folder", entry.name.casefold()))
    return FolderListing(
        path=path,
        parent=path.parent if path.parent != path else None,
        entries=tuple(entries[:limit]),
        truncated=len(entries) > limit,
    )
