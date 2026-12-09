"""Verify the folder listing behind the Paths page picker."""

from pathlib import Path

import pytest

from lychd.system.browse import list_folder


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """Create folders, files, a hidden file and a broken symlink.

    Args:
        tmp_path: Temporary directory for this test.

    Returns:
        The folder to list.
    """
    root = tmp_path.resolve()
    for name in ("beta", "Alpha"):
        (root / name).mkdir()
    for name in ("b.txt", "a.pdf", ".hidden"):
        (root / name).write_text("x", encoding="utf-8")
    (root / "broken").symlink_to(root / "nowhere")
    return root


@pytest.mark.unit
def test_folders_come_first_sorted_by_name(folder: Path) -> None:
    """List folders, then files, each sorted without regard to case; skip hidden and broken entries."""
    listing = list_folder(folder)

    assert [(entry.name, entry.kind) for entry in listing.entries] == [
        ("Alpha", "folder"),
        ("beta", "folder"),
        ("a.pdf", "file"),
        ("b.txt", "file"),
    ]
    assert listing.parent == folder.parent
    assert listing.truncated is False


@pytest.mark.unit
def test_hidden_entries_on_request(folder: Path) -> None:
    """Include dotfiles when asked."""
    assert ".hidden" in [entry.name for entry in list_folder(folder, show_hidden=True).entries]


@pytest.mark.unit
def test_listing_is_capped(folder: Path) -> None:
    """Stop at the limit and say the list is incomplete."""
    listing = list_folder(folder, limit=2)
    assert [entry.name for entry in listing.entries] == ["Alpha", "beta"]
    assert listing.truncated is True


@pytest.mark.unit
def test_top_of_the_disk_has_no_parent() -> None:
    """Report no parent for the filesystem root."""
    assert list_folder("/").parent is None


@pytest.mark.unit
def test_missing_path_and_file_are_refused(folder: Path) -> None:
    """Raise for a path that does not exist, and for a file."""
    with pytest.raises(FileNotFoundError):
        list_folder(folder / "missing")
    with pytest.raises(NotADirectoryError):
        list_folder(folder / "a.pdf")
