"""Publish a set of generated files as one directory, replacing the previous set together."""

import shutil
from collections.abc import Mapping
from pathlib import Path
from tempfile import mkdtemp
from typing import Final

MARKER: Final = ".lychd-generated"
"""File that marks a directory as owned by lychd bind. Only a marked directory is ever replaced."""


def replace_directory(target: Path, files: Mapping[str, str]) -> list[Path]:
    """Write files into a fresh directory, then swap it in place of the target.

    Files left over from an earlier run, such as a deleted rune's container, disappear with the old
    directory. If writing fails, the target is left as it was. The swap is two renames, so a reader
    may briefly find no directory, but never a mix of old and new files.

    Args:
        target (Path): Directory to create or replace. Missing parents are created.
        files (Mapping[str, str]): UTF-8 file contents keyed by plain file name.

    Returns:
        list[Path]: Paths of the written files under the target, in name order.

    Raises:
        FileExistsError: The target exists but is not a directory, or is a non-empty directory
            that lychd bind did not create.
        ValueError: A file name is empty, hidden, or contains a path separator.
        OSError: A directory or file cannot be created, written or renamed.
    """
    _check_names(files)
    if target.exists() and not _owned(target):
        message = f"{target} exists and was not created by lychd bind. Choose an empty or new directory."
        raise FileExistsError(message)

    target.parent.mkdir(parents=True, exist_ok=True)
    staged = Path(mkdtemp(dir=target.parent, prefix=f".{target.name}.new-"))
    try:
        (staged / MARKER).write_text("", encoding="utf-8")
        for name, text in files.items():
            (staged / name).write_text(text, encoding="utf-8")
        retired = _swap(staged, target)
    except BaseException:
        shutil.rmtree(staged, ignore_errors=True)
        raise
    if retired is not None:
        shutil.rmtree(retired, ignore_errors=True)
    return [target / name for name in sorted(files)]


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


def _swap(staged: Path, target: Path) -> Path | None:
    """Move the target aside and the staged directory into its place.

    Args:
        staged (Path): Complete new directory beside the target.
        target (Path): Directory to replace, which may not exist.

    Returns:
        Path | None: Directory now holding the previous target, for the caller to delete, or None
            if there was no previous target.

    Raises:
        OSError: A rename failed. The previous target is back in place.
    """
    if not target.exists():
        staged.replace(target)
        return None
    retired = Path(mkdtemp(dir=target.parent, prefix=f".{target.name}.old-"))
    target.replace(retired / target.name)
    try:
        staged.replace(target)
    except BaseException:
        (retired / target.name).replace(target)
        retired.rmdir()
        raise
    return retired


def _owned(target: Path) -> bool:
    """Check whether a path may be replaced.

    Args:
        target (Path): Existing path.

    Returns:
        bool: True for an empty directory or one containing the marker file.
    """
    return target.is_dir() and ((target / MARKER).is_file() or not any(target.iterdir()))
