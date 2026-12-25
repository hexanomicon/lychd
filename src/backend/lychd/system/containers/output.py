"""Publish a set of generated files as one directory, replacing the previous set together."""

import shutil
from collections.abc import Mapping
from pathlib import Path
from tempfile import mkdtemp
from typing import Final

MARKER: Final = ".lychd-generated"
"""File that marks a directory as owned by lychd bind. Only a marked directory is ever replaced."""


def replace_directory(target: Path, files: Mapping[str, str], staging: Path) -> None:
    """Write files into a fresh directory, then swap it in place of the target.

    Files left over from an earlier run, such as a deleted rune's container, disappear with the old
    directory. If writing fails, the target is left as it was. The swap is two renames, so a reader
    may briefly find no directory, but never a mix of old and new files.

    Args:
        target (Path): Directory to create or replace. Missing parents are created.
        files (Mapping[str, str]): UTF-8 file contents keyed by plain file name.
        staging (Path): Existing or new directory on the same filesystem for temporary copies. It must
            lie outside any directory a service manager searches, because Podman also reads hidden ones.

    Raises:
        FileExistsError: The target exists but is not a directory, or is a non-empty directory
            that lychd bind did not create.
        ValueError: A file name is empty, hidden, or contains a path separator.
        OSError: A directory or file cannot be created, written or renamed.
    """
    _check_names(files)
    check_owned(target)

    target.parent.mkdir(parents=True, exist_ok=True)
    staging.mkdir(parents=True, exist_ok=True)
    staged = Path(mkdtemp(dir=staging, prefix=f".{target.name}.new-"))
    try:
        (staged / MARKER).write_text("", encoding="utf-8")
        for name, text in files.items():
            (staged / name).write_text(text, encoding="utf-8")
        retired = _swap(staged, target, staging)
    except BaseException:
        shutil.rmtree(staged, ignore_errors=True)
        raise
    if retired is not None:
        shutil.rmtree(retired, ignore_errors=True)


def remove_directory(target: Path, staging: Path) -> None:
    """Remove a generated directory, or do nothing if it does not exist.

    The directory leaves its place in one rename, so an interruption never leaves part of it there.

    Args:
        target (Path): Directory to remove.
        staging (Path): Existing directory on the same filesystem, as for replace_directory.

    Raises:
        FileExistsError: The target holds files that lychd bind did not create.
        OSError: The directory cannot be moved.
    """
    check_owned(target)
    if not target.exists():
        return
    retired = Path(mkdtemp(dir=staging, prefix=f".{target.name}.old-"))
    try:
        target.replace(retired / target.name)
    finally:
        shutil.rmtree(retired, ignore_errors=True)


def _check_names(files: Mapping[str, str]) -> None:
    """Accept only plain, visible file names.

    Args:
        files (Mapping[str, str]): Files keyed by name.

    Raises:
        ValueError: A name is empty, hidden, or contains a path separator.
    """
    for name in files:
        if not name or name.startswith(".") or Path(name).name != name or "\\" in name:
            message = f"Invalid generated file name: {name!r}"
            raise ValueError(message)


def _swap(staged: Path, target: Path, staging: Path) -> Path | None:
    """Move the target aside and the staged directory into its place.

    Args:
        staged (Path): Complete new directory.
        target (Path): Directory to replace, which may not exist.
        staging (Path): Directory that temporarily receives the previous target.

    Returns:
        Path | None: Directory now holding the previous target, for the caller to delete, or None
            if there was no previous target.

    Raises:
        OSError: A rename failed. The previous target is back in place.
    """
    if not target.exists():
        staged.replace(target)
        return None
    retired = Path(mkdtemp(dir=staging, prefix=f".{target.name}.old-"))
    previous = retired / target.name
    try:
        target.replace(previous)
        staged.replace(target)
    except BaseException:
        if previous.exists():
            previous.replace(target)
        retired.rmdir()
        raise
    return retired


def check_owned(target: Path) -> None:
    """Refuse a path that lychd bind may not replace or remove.

    Args:
        target (Path): Path that is absent, empty, or holds an earlier generated set.

    Raises:
        FileExistsError: The path is a symbolic link or not a directory, holds files without the
            marker, or holds a subdirectory, such as an operator's drop-ins. Bind creates none of these.
    """
    if not target.is_symlink():
        if not target.exists():
            return
        if target.is_dir():
            entries = list(target.iterdir())
            folders = [entry for entry in entries if entry.is_dir()]
            if folders and (target / MARKER).is_file():
                message = (
                    f"{', '.join(map(str, folders))} was not created by lychd bind and would be deleted. Move it away."
                )
                raise FileExistsError(message)
            if not entries or (target / MARKER).is_file():
                return
    message = f"{target} exists and was not created by lychd bind. Move it away, then run bind again."
    raise FileExistsError(message)
