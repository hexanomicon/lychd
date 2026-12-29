"""Verify folder creation, permissions, seeding and administrator steps."""

import os
import shlex
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest

from lychd.config.seed import seed_codex
from lychd.system.layout import LAYOUT, PathState, Storage
from lychd.system.layout.admin import AdminStep, write_script
from lychd.system.layout.filesystems import GenericFilesystem, LinuxFilesystem
from lychd.system.layout.install import InstallOutcome, install_layout
from lychd.system.paths import SystemRoots

posix_only = pytest.mark.skipif(os.name != "posix", reason="needs POSIX permissions")


@pytest.fixture
def roots(tmp_path: Path) -> SystemRoots:
    """Place every root under a missing parent folder.

    Args:
        tmp_path (Path): Temporary directory.

    Returns:
        SystemRoots: Roots that do not exist yet.
    """
    return SystemRoots(tmp_path / "config/lychd", tmp_path / "data/lychd", tmp_path / "cache/lychd")


@pytest.mark.unit
def test_fresh_install_then_rerun(roots: SystemRoots) -> None:
    """Create everything once, and leave an edited file alone on the rerun.

    Args:
        roots (SystemRoots): Missing roots.
    """
    first = install_layout(GenericFilesystem(), roots, seed_codex)
    assert first.complete
    assert {result.outcome for result in first.results} == {InstallOutcome.CREATED}
    assert all((spec.root.locate(roots) / spec.relative).is_dir() for spec in LAYOUT)

    roots.config_file.write_text("# edited\n", encoding="utf-8")
    second = install_layout(GenericFilesystem(), roots, seed_codex)
    assert {result.outcome for result in second.results} == {InstallOutcome.PRESENT}
    assert roots.config_file.read_text(encoding="utf-8") == "# edited\n"


@pytest.mark.unit
@posix_only
def test_new_folders_are_private_and_existing_modes_stay(roots: SystemRoots) -> None:
    """Give new folders and their new parents mode 0700 without changing existing ones.

    Args:
        roots (SystemRoots): Missing roots.
    """
    lab = roots.data / "lab"
    lab.mkdir(parents=True)
    lab.chmod(0o755)

    install_layout(GenericFilesystem(), roots, seed_codex)

    assert lab.stat().st_mode & 0o777 == 0o755
    for path in (roots.config.parent, roots.config, roots.data / "postgres", roots.data / "postgres/data"):
        assert path.stat().st_mode & 0o777 == 0o700


@pytest.mark.unit
def test_blocked_config_is_not_seeded(roots: SystemRoots) -> None:
    """Skip starter files when a config folder is blocked, and still create the data folders.

    Args:
        roots (SystemRoots): Missing roots.
    """
    roots.config.mkdir(parents=True)
    (roots.config / "runes").touch()
    seed = Mock()

    report = install_layout(GenericFilesystem(), roots, seed)

    seed.assert_not_called()
    assert not report.complete
    assert not report.steps
    assert (roots.data / "postgres/data").is_dir()
    assert os.listdir(roots.config) == ["runes"]  # noqa: PTH208


@pytest.mark.unit
@posix_only
def test_foreign_parent_needs_one_admin_step(roots: SystemRoots, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ask an administrator only for the first missing folder.

    Args:
        roots (SystemRoots): Missing roots.
        monkeypatch (pytest.MonkeyPatch): Simulates a parent that belongs to another user.
    """
    user, group, mkdir = os.getuid(), os.getgid(), Path.mkdir

    def refuse(self: Path, mode: int = 0o777, *, parents: bool = False, exist_ok: bool = False) -> None:
        """Refuse only the parent of the data root.

        Args:
            self (Path): Folder to create.
            mode (int): Permissions.
            parents (bool): Whether to create parents.
            exist_ok (bool): Whether to accept an existing folder.

        Raises:
            PermissionError: The folder is the parent of the data root.
        """
        if self == roots.data.parent:
            raise PermissionError(13, "Permission denied", str(self))
        mkdir(self, mode, parents=parents, exist_ok=exist_ok)

    monkeypatch.setattr(Path, "mkdir", refuse)
    monkeypatch.setattr("lychd.system.layout.install.os.getuid", Mock(side_effect=[user + 1, user] * 20))

    report = install_layout(GenericFilesystem(), roots, seed_codex)

    owner = ("-o", str(user), "-g", str(group))
    assert [step.command for step in report.steps] == [
        ("install", "-d", "-m", "0700", *owner, "--", str(roots.data.parent))
    ]
    assert roots.config_file.is_file()
    assert not report.complete


@pytest.mark.unit
@posix_only
def test_script_is_private_and_quoted(tmp_path: Path) -> None:
    """Quote paths, keep reasons inside comments, and replace an earlier script instead of following a link.

    Args:
        tmp_path (Path): Stands in for the `reactor/` folder.
    """
    victim = tmp_path / "victim"
    victim.write_text("safe", encoding="utf-8")
    (tmp_path / "admin.sh").symlink_to(victim)
    step = AdminStep("two\nlines", ("rmdir", "--", "/a b/$(id)"))

    script = write_script([step, step], "admin.sh", tmp_path)

    lines = script.read_text(encoding="utf-8").splitlines()
    assert script.stat().st_mode & 0o777 == 0o600
    assert not script.is_symlink()
    assert victim.read_text(encoding="utf-8") == "safe"
    assert lines[-2:] == ["# two lines", shlex.join(step.command)]
    assert lines.count("# two lines") == 1


@pytest.mark.unit
def test_script_without_private_folder_goes_to_a_new_directory(tmp_path: Path) -> None:
    """Never write into a linked private folder.

    Args:
        tmp_path (Path): Holds the linked folder.
    """
    (tmp_path / "real").mkdir()
    (tmp_path / "reactor").symlink_to(tmp_path / "real", target_is_directory=True)

    script = write_script([AdminStep("why", ("true",))], "admin.sh", tmp_path / "reactor")

    assert not script.is_relative_to(tmp_path)
    assert not any((tmp_path / "real").iterdir())
    script.unlink()
    script.parent.rmdir()


@pytest.mark.unit
@pytest.mark.parametrize("failure", [None, "missing", "refused"])
def test_btrfs_database_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str | None) -> None:
    """Create a subvolume, or fall back to a regular directory and explain why.

    Args:
        tmp_path (Path): Temporary parent of the database folder.
        monkeypatch (pytest.MonkeyPatch): Replaces the filesystem type and the btrfs command.
        failure (str | None): How the btrfs command fails.
    """
    path = tmp_path / "postgres/data"

    def btrfs(command: list[str], **_options: object) -> None:
        """Stand in for the btrfs command.

        Args:
            command (list[str]): Command line.
            _options (object): Ignored.

        Raises:
            FileNotFoundError: The command is missing.
            subprocess.CalledProcessError: The command refuses.
        """
        if failure == "missing":
            raise FileNotFoundError
        if failure == "refused":
            raise subprocess.CalledProcessError(1, command, stderr="ERROR: no space\n")
        assert command == ["btrfs", "subvolume", "create", str(path)]
        path.mkdir()

    monkeypatch.setattr(LinuxFilesystem, "filesystem_type", Mock(return_value="btrfs"))
    monkeypatch.setattr("lychd.system.layout.filesystems.linux.subprocess.run", btrfs)

    note = LinuxFilesystem().create(path, Storage.SUBVOLUME)

    assert LinuxFilesystem().inspect_path(tmp_path, Path("postgres/data")).state is PathState.PRESENT
    expected = {None: None, "missing": "Install btrfs-progs", "refused": "no space"}[failure]
    assert note is None if expected is None else expected in str(note)
