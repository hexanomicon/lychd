"""List files and directories visible to the current process with `list_folder`."""

import os
from collections.abc import Iterator
from dataclasses import dataclass
from heapq import nsmallest
from pathlib import Path
from typing import Literal

type EntryKind = Literal["folder", "file"]


@dataclass(frozen=True, slots=True)
class FolderEntry:
    """A directory entry with its name, absolute path and target kind."""

    name: str
    path: Path
    kind: EntryKind


@dataclass(frozen=True, slots=True)
class FolderListing:
    """A resolved directory, its optional parent and the first entries in display order."""

    path: Path
    parent: Path | None
    entries: tuple[FolderEntry, ...]
    truncated: bool


def _entries(items: Iterator[os.DirEntry[str]], *, show_hidden: bool) -> Iterator[FolderEntry]:
    """Select regular files and directories, following links to determine their kind.

    Args:
        items (Iterator[os.DirEntry[str]]): Entries from an open directory scan.
        show_hidden (bool): Include names beginning with a dot.

    Yields:
        FolderEntry: The entry name and path as they appear in the scanned directory.

    Raises:
        OSError: The filesystem could not list an entry or determine its kind.
    """
    for item in items:
        if not show_hidden and item.name.startswith("."):
            continue
        if item.is_dir():
            yield FolderEntry(item.name, Path(item.path), "folder")
        elif item.is_file():
            yield FolderEntry(item.name, Path(item.path), "file")


def list_folder(raw: str | Path, *, show_hidden: bool = False, limit: int = 500) -> FolderListing:
    """Read one directory's metadata, ordering directories first and then files by name.

    The scan skips broken links and special files. It retains at most one entry beyond
    the requested limit to determine whether additional entries exist.

    Args:
        raw (str | Path): An absolute directory path or a path beginning with a home-directory tilde.
        show_hidden (bool): Include entries whose names begin with a dot.
        limit (int): Maximum number of entries to return.

    Returns:
        FolderListing: The resolved directory, its parent (None at a filesystem root),
            the selected entries and whether more matched.

    Raises:
        ValueError: The expanded path is relative or the limit is negative.
        RuntimeError: The requested home directory could not be determined.
        OSError: The path does not exist, is not a directory, or its metadata cannot be read.
    """
    path = Path(raw).expanduser()
    if not path.is_absolute():
        msg = "The directory path must be absolute or start with a home-directory tilde."
        raise ValueError(msg)
    if limit < 0:
        msg = "The entry limit must be nonnegative."
        raise ValueError(msg)
    path = path.resolve(strict=True)
    with os.scandir(path) as items:
        selected = nsmallest(
            limit + 1,
            _entries(items, show_hidden=show_hidden),
            key=lambda entry: (entry.kind != "folder", entry.name.casefold(), entry.name),
        )
    return FolderListing(
        path=path,
        parent=None if path == path.parent else path.parent,
        entries=tuple(selected[:limit]),
        truncated=len(selected) > limit,
    )
