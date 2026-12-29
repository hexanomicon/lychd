"""Verify the layout list and its comparison with the disk."""

from pathlib import Path
from unittest.mock import Mock

import pytest

from lychd.system.layout import LAYOUT, LayoutService, PathState, Root, Storage, UninstallScope
from lychd.system.layout.filesystems import GenericFilesystem, LinuxFilesystem
from lychd.system.layout.filesystems.linux import mount_type
from lychd.system.paths import SystemRoots

MOUNTS = r"""/dev/sda1 / ext4 rw 0 0
/dev/sdb1 /home btrfs rw 0 0
/dev/sdc1 /home/a\040b xfs rw 0 0
tmpfs /home/a\040b tmpfs rw 0 0
"""


@pytest.mark.unit
def test_layout_lists_parents_first_without_shared_folders() -> None:
    """No entry covers a folder of another scope, and only the database is a subvolume."""
    keys = [(spec.root, spec.relative) for spec in LAYOUT]
    assert len(keys) == len(set(keys))
    for index, spec in enumerate(LAYOUT):
        assert not spec.relative.is_absolute()
        for other in LAYOUT[index + 1 :]:
            if other.root is spec.root:
                assert not spec.relative.is_relative_to(other.relative)
                assert spec.scope is other.scope or not other.relative.is_relative_to(spec.relative)
    assert (Root.CONFIG, Path()) not in keys
    assert (Root.DATA, Path()) not in keys
    assert [spec.scope for spec in LAYOUT if spec.storage is Storage.SUBVOLUME] == [UninstallScope.DATABASE]


@pytest.mark.unit
def test_status_changes_nothing(tmp_path: Path) -> None:
    """Report found and missing folders without creating any.

    Args:
        tmp_path (Path): Temporary parent of the user directories.
    """
    roots = SystemRoots(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    (roots.data / "lab").mkdir(parents=True)

    report = LayoutService(GenericFilesystem(), roots).status()

    present = [entry.spec.scope for entry in report.entries if entry.inspection.state is PathState.PRESENT]
    assert present == [UninstallScope.LAB]
    assert len(report.entries) == len(LAYOUT)
    assert sorted(tmp_path.rglob("*")) == [roots.data, roots.data / "lab"]


@pytest.mark.unit
def test_inspection_names_the_obstacle(tmp_path: Path) -> None:
    """Block on files and symlinks below the root, including in a parent folder.

    Args:
        tmp_path (Path): Temporary root.
    """
    (tmp_path / "real/data").mkdir(parents=True)
    (tmp_path / "file").touch()
    (tmp_path / "link").symlink_to(tmp_path / "real", target_is_directory=True)
    inspect = GenericFilesystem().inspect_path

    assert inspect(tmp_path, Path("real/data")).state is PathState.PRESENT
    assert inspect(tmp_path, Path("gone/data")).state is PathState.MISSING
    assert inspect(tmp_path, Path("file")).reason == "file is not a directory"
    assert inspect(tmp_path, Path("file/data")).reason == "file is not a directory"
    assert inspect(tmp_path, Path("link/data")).reason == "link is a symlink"


@pytest.mark.unit
def test_inspection_accepts_a_symlinked_root(tmp_path: Path) -> None:
    """Follow a root the user symlinked, and block when its target is gone.

    Args:
        tmp_path (Path): Temporary parent of the roots.
    """
    (tmp_path / "real/lab").mkdir(parents=True)
    (tmp_path / "root").symlink_to(tmp_path / "real", target_is_directory=True)
    (tmp_path / "broken").symlink_to(tmp_path / "gone", target_is_directory=True)
    inspect = GenericFilesystem().inspect_path

    assert inspect(tmp_path / "root", Path("lab")).state is PathState.PRESENT
    assert inspect(tmp_path / "broken", Path("lab")).reason == "broken is a broken symlink"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("path", "expected"),
    [("/etc", "ext4"), ("/home/user", "btrfs"), ("/homes", "ext4"), ("/home/a b/c", "tmpfs")],
)
def test_mount_type_picks_the_deepest_latest_mount(path: str, expected: str) -> None:
    """Match whole path components, decode spaces and let later mounts win.

    Args:
        path (str): Path to look up.
        expected (str): Filesystem type of its mount.
    """
    assert mount_type(Path(path), MOUNTS) == expected


@pytest.mark.unit
def test_snapshots_need_btrfs_and_a_subvolume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Accept a missing folder or a subvolume on Btrfs, and refuse a regular directory.

    Args:
        tmp_path (Path): Temporary parent of the database folder.
        monkeypatch (pytest.MonkeyPatch): Simulates the filesystem type and inode number.
    """
    database = tmp_path / "data"
    filesystem = LinuxFilesystem()
    monkeypatch.setattr(LinuxFilesystem, "filesystem_type", Mock(return_value="btrfs"))
    assert filesystem.supports_snapshots(database)

    database.mkdir()
    for inode, expected in ((257, False), (256, True)):
        with monkeypatch.context() as patch:
            patch.setattr(Path, "lstat", Mock(return_value=Mock(st_ino=inode)))
            supported = filesystem.supports_snapshots(database)
        assert supported is expected

    monkeypatch.setattr(LinuxFilesystem, "filesystem_type", Mock(return_value="ext4"))
    assert not filesystem.supports_snapshots(database)
