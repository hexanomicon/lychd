"""Verify folder metadata and result limits against the host filesystem."""

import errno
from pathlib import Path

import pytest

from lychd.system.browse import FolderEntry, list_folder

pytestmark = pytest.mark.integration


def test_sorted_visible_entries_and_limits(tmp_path: Path) -> None:
    """Return directories first, cap the sorted entries and count only visible items.

    Args:
        tmp_path (Path): Isolated directory for the scan.
    """
    root = tmp_path.resolve()
    (root / "alpha.txt").touch()
    (root / "zebra").mkdir()
    (root / ".hidden").touch()
    (root / "Beta").mkdir()
    listing = list_folder(root, limit=3)
    assert listing.path == root
    assert listing.parent == root.parent
    assert listing.entries == (
        FolderEntry("Beta", root / "Beta", "folder"),
        FolderEntry("zebra", root / "zebra", "folder"),
        FolderEntry("alpha.txt", root / "alpha.txt", "file"),
    )
    assert not listing.truncated
    capped = list_folder(root, limit=1)
    assert capped.entries == listing.entries[:1]
    assert capped.truncated
    with_hidden = list_folder(root, show_hidden=True)
    assert [entry.name for entry in with_hidden.entries] == ["Beta", "zebra", ".hidden", "alpha.txt"]


def test_home_and_relative_paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Expand a home directory and reject paths relative to the service working directory.

    Args:
        tmp_path (Path): Temporary home directory with one child directory.
        monkeypatch (pytest.MonkeyPatch): Point home lookups at the isolated directory.
    """
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    folder = tmp_path / "input"
    folder.mkdir()
    assert list_folder("~/input").path == folder.resolve()
    for relative in ("", ".", "input"):
        with pytest.raises(ValueError, match="absolute"):
            list_folder(relative)


def test_native_errors_and_empty_limit(tmp_path: Path) -> None:
    """Distinguish a missing directory, an ordinary file and a scan with zero results requested.

    Args:
        tmp_path (Path): Directory in which to create a regular file.
    """
    assert not list_folder(tmp_path, limit=0).truncated
    file = tmp_path / "document"
    file.touch()
    empty = list_folder(tmp_path, limit=0)
    assert empty.entries == ()
    assert empty.truncated
    with pytest.raises(ValueError, match="limit"):
        list_folder(tmp_path, limit=-1)
    with pytest.raises(FileNotFoundError):
        list_folder(tmp_path / "missing")
    with pytest.raises(NotADirectoryError):
        list_folder(file)


def test_symlink_targets_determine_kind(tmp_path: Path) -> None:
    """Report links to files and directories under the link name, skipping dangling links.

    Args:
        tmp_path (Path): Directory for link targets and their separate listing directory.
    """
    directory = tmp_path / "directory"
    directory.mkdir()
    file = tmp_path / "file"
    file.touch()
    links = tmp_path / "links"
    links.mkdir()
    try:
        (links / "dir-link").symlink_to(directory, target_is_directory=True)
    except OSError as error:
        if error.errno in {errno.EPERM, errno.ENOTSUP} or getattr(error, "winerror", None) == 1314:
            pytest.skip("This filesystem or account does not support creating symlinks.")
        raise
    (links / "file-link").symlink_to(file)
    (links / "dangling").symlink_to(tmp_path / "absent")
    assert [(entry.name, entry.kind) for entry in list_folder(links).entries] == [
        ("dir-link", "folder"),
        ("file-link", "file"),
    ]
