"""Verify that generated files replace the previous set together and nothing else."""

from pathlib import Path

import pytest

from lychd.system.containers.output import MARKER, remove_directory, replace_directory


@pytest.mark.unit
def test_new_set_replaces_old_set(tmp_path: Path) -> None:
    """Drop files from the previous run that are not in the new set.

    Args:
        tmp_path (Path): Parent of the output directory.
    """
    target = tmp_path / "quadlet"
    replace_directory(target, {"a.container": "a", "b.container": "b"}, tmp_path)

    replace_directory(target, {"b.container": "new"}, tmp_path)

    assert sorted(path.name for path in target.iterdir()) == [MARKER, "b.container"]
    assert (target / "b.container").read_text() == "new"
    assert [path.name for path in tmp_path.iterdir()] == ["quadlet"]


@pytest.mark.unit
def test_foreign_directory_is_never_replaced(tmp_path: Path) -> None:
    """Refuse a non-empty directory that bind did not create, and leave it untouched.

    Args:
        tmp_path (Path): Directory holding someone else's file.
    """
    (tmp_path / "mine.container").write_text("keep")

    with pytest.raises(FileExistsError, match="was not created by lychd bind"):
        replace_directory(tmp_path, {"a.container": "a"}, tmp_path)

    assert [path.name for path in tmp_path.iterdir()] == ["mine.container"]


@pytest.mark.unit
@pytest.mark.parametrize("name", ["", ".hidden", "../escape", "sub/file"])
def test_unsafe_file_names_are_rejected(tmp_path: Path, name: str) -> None:
    """Accept only plain names inside the target directory.

    Args:
        tmp_path (Path): Parent of the output directory.
        name (str): Unsafe file name.
    """
    with pytest.raises(ValueError, match="Invalid generated file name"):
        replace_directory(tmp_path / "out", {name: "x"}, tmp_path)

    assert not (tmp_path / "out").exists()


@pytest.mark.unit
def test_operator_folder_in_a_generated_directory_is_kept(tmp_path: Path) -> None:
    """Refuse to delete drop-ins that an operator added beside the generated files.

    Args:
        tmp_path (Path): Parent of the generated directory.
    """
    target = tmp_path / "lychd"
    replace_directory(target, {"a.container": "a"}, tmp_path)
    drop_in = target / "a.container.d" / "mine.conf"
    drop_in.parent.mkdir()
    drop_in.write_text("keep")

    with pytest.raises(FileExistsError, match=r"a\.container\.d was not created by lychd bind"):
        replace_directory(target, {"a.container": "b"}, tmp_path)

    assert drop_in.read_text() == "keep"


@pytest.mark.unit
@pytest.mark.parametrize("exists", [True, False])
def test_symbolic_link_is_never_replaced(tmp_path: Path, *, exists: bool) -> None:
    """Refuse a linked target, whether or not the link works.

    Args:
        tmp_path (Path): Parent of the link.
        exists (bool): Whether the link leads to a directory.
    """
    target = tmp_path / "lychd"
    if exists:
        (tmp_path / "real").mkdir()
    target.symlink_to(tmp_path / "real")

    with pytest.raises(FileExistsError, match="was not created by lychd bind"):
        replace_directory(target, {"a.container": "a"}, tmp_path)

    assert target.is_symlink()


@pytest.mark.unit
def test_interrupted_removal_leaves_nothing_behind_in_place(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Take the whole directory away before deleting any file in it.

    Args:
        tmp_path (Path): Parent of the output directory.
        monkeypatch (pytest.MonkeyPatch): Interrupts the deletion.
    """

    def interrupt(*_: object, **__: object) -> None:
        """Stand in for Ctrl-C during the deletion.

        Raises:
            KeyboardInterrupt: Always.
        """
        raise KeyboardInterrupt

    target = tmp_path / "quadlet"
    replace_directory(target, {"a.container": "a"}, tmp_path)
    monkeypatch.setattr("shutil.rmtree", interrupt)

    with pytest.raises(KeyboardInterrupt):
        remove_directory(target, tmp_path)

    assert not target.exists()


@pytest.mark.unit
def test_failed_swap_leaves_no_temporary_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Clean up when the previous set cannot be moved aside.

    Args:
        tmp_path (Path): Parent of the output directory.
        monkeypatch (pytest.MonkeyPatch): Makes every rename fail.
    """

    def fail(*_: object) -> None:
        """Stand in for a rename across filesystems.

        Raises:
            OSError: Always.
        """
        raise OSError

    target = tmp_path / "quadlet"
    replace_directory(target, {"a.container": "a"}, tmp_path)
    monkeypatch.setattr(Path, "replace", fail)

    with pytest.raises(OSError):  # noqa: PT011 - the fake error has no message
        replace_directory(target, {"a.container": "b"}, tmp_path)

    assert [path.name for path in tmp_path.iterdir()] == ["quadlet"]
    assert (target / "a.container").read_text() == "a"
