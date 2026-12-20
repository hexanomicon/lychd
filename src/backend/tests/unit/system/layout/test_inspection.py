"""Verify read-only inspection, the install plan and mount-type lookup."""

from pathlib import Path

import pytest

from lychd.system.layout import LayoutService, PathSpec, StatusPathState
from lychd.system.layout.filesystems import GenericFilesystem, LinuxFilesystem
from lychd.system.layout.filesystems import linux as linux_filesystem
from lychd.system.layout.filesystems.linux import mount_type
from lychd.system.layout.schemas import DeleteScope
from lychd.system.paths import SystemPaths


def _roots(tmp_path: Path) -> SystemPaths:
    """Build separate config, data and cache roots under a temporary folder.

    Args:
        tmp_path (Path): Temporary parent folder.

    Returns:
        SystemPaths: Roots that do not exist yet.
    """
    return SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache")


@pytest.mark.unit
def test_inspect_path_states(tmp_path: Path) -> None:
    """A folder is present, a missing path is missing, and a file or symlink in the way is blocked.

    Args:
        tmp_path (Path): Temporary folder holding one example of each case.
    """
    (tmp_path / "folder").mkdir()
    (tmp_path / "file").touch()
    (tmp_path / "link").symlink_to(tmp_path / "folder")
    filesystem = GenericFilesystem()

    def state(name: str) -> StatusPathState:
        """Inspect one example path.

        Args:
            name (str): Name of the example under the temporary folder.

        Returns:
            StatusPathState: What was found.
        """
        return filesystem.inspect_path(PathSpec(tmp_path / name, DeleteScope.LAB)).state

    assert state("folder") is StatusPathState.PRESENT
    assert state("missing") is StatusPathState.MISSING
    assert state("file") is StatusPathState.BLOCKED
    assert state("link") is StatusPathState.BLOCKED
    assert filesystem.inspect_path(PathSpec(tmp_path / "link", DeleteScope.LAB)).reason == "a symlink is in the way"


@pytest.mark.unit
def test_plan_install_lists_only_missing_paths(tmp_path: Path) -> None:
    """Present and blocked paths are left out of the plan, and planning changes nothing.

    Args:
        tmp_path (Path): Temporary parent of the roots.
    """
    roots = _roots(tmp_path)
    (roots.data / "core").mkdir(parents=True)
    (roots.data / "lab").touch()
    before = sorted(tmp_path.rglob("*"))

    service = LayoutService(GenericFilesystem(), roots)
    planned = {spec.path for spec in service.plan_install()}

    assert planned == {spec.path for spec in service.desired()} - {roots.data / "core", roots.data / "lab"}
    assert sorted(tmp_path.rglob("*")) == before


@pytest.mark.unit
def test_status_on_fresh_roots(tmp_path: Path) -> None:
    """On fresh roots every path is missing, no snapshots are offered and nothing is created.

    Args:
        tmp_path (Path): Empty temporary parent of the roots.
    """
    report = LayoutService(GenericFilesystem(), _roots(tmp_path)).status()

    assert {inspection.state for _, inspection in report.entries} == {StatusPathState.MISSING}
    assert report.database_filesystem is None
    assert not report.supports_snapshots
    assert list(tmp_path.iterdir()) == []


MOUNTS = """\
/dev/sda1 / ext4 rw 0 0
/dev/sda2 /home btrfs rw 0 0
tmpfs /home/user/My\\040Data tmpfs rw 0 0
/dev/sda3 /home btrfs rw,subvol=/@home 0 0
"""


@pytest.mark.unit
@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/var/lib", "ext4"),
        ("/home/user/.local/share/lychd", "btrfs"),
        ("/home/user/My Data/lychd", "tmpfs"),
        ("/home/user/My", "btrfs"),
    ],
)
def test_mount_type_picks_deepest_mount(path: str, expected: str) -> None:
    """The deepest mount wins, octal escapes are decoded, and a prefix of a name is not a match.

    Args:
        path (str): Path to look up.
        expected (str): Filesystem type of the mount that should contain it.
    """
    assert mount_type(Path(path), MOUNTS) == expected


@pytest.mark.unit
def test_mount_type_without_match() -> None:
    """A path outside every listed mount has no type."""
    assert mount_type(Path("/srv"), "/dev/sda2 /home btrfs rw 0 0\n") is None


@pytest.mark.unit
def test_linux_type_of_missing_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A missing path takes the type of its nearest existing ancestor; unreadable procfs gives None.

    Args:
        tmp_path (Path): Existing folder standing in for a Btrfs mount.
        monkeypatch (pytest.MonkeyPatch): Points the adapter at a fake mounts file.
    """
    mounts = tmp_path / "mounts"
    mounts.write_text(f"/dev/sda1 / ext4 rw 0 0\n/dev/sda2 {tmp_path.resolve()} btrfs rw 0 0\n", encoding="utf-8")
    monkeypatch.setattr(linux_filesystem, "_MOUNTS", mounts)
    filesystem = LinuxFilesystem()
    database = tmp_path / "data/postgres/data"

    assert filesystem.filesystem_type(database) == "btrfs"
    assert filesystem.supports_snapshots(database)

    monkeypatch.setattr(linux_filesystem, "_MOUNTS", tmp_path / "absent")
    assert filesystem.filesystem_type(database) is None
