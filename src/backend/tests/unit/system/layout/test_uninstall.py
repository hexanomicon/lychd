"""Verify that uninstall removes only what it should, and refuses unsafe paths."""

import os
from pathlib import Path
from unittest.mock import Mock

import pytest

from lychd.config.seed import seed_codex
from lychd.system.layout import UninstallScope
from lychd.system.layout.filesystems import GenericFilesystem
from lychd.system.layout.install import install_layout
from lychd.system.layout.uninstall import plan_uninstall, remove_targets
from lychd.system.paths import SystemRoots

pytestmark = [pytest.mark.unit, pytest.mark.skipif(os.name != "posix", reason="uninstall supports only Linux so far")]


@pytest.fixture
def roots(tmp_path: Path) -> SystemRoots:
    """Install LychD in a temporary directory with one file per group.

    Args:
        tmp_path (Path): Temporary directory.

    Returns:
        SystemRoots: Installed roots.
    """
    roots = SystemRoots(tmp_path / "config/lychd", tmp_path / "data/lychd", tmp_path / "cache/lychd")
    install_layout(GenericFilesystem(), roots, seed_codex)
    for name in ("core", "compositions", "lab", "postgres/data", "postgres/snapshots"):
        (roots.data / name / "file").write_text("x", encoding="utf-8")
    (roots.cache / "file").write_text("x", encoding="utf-8")
    roots.policy_file.write_text("", encoding="utf-8")
    return roots


def _uninstall(roots: SystemRoots, keep: set[UninstallScope]) -> None:
    """Run a complete uninstall that must succeed.

    Args:
        roots (SystemRoots): Installed roots.
        keep (set[UninstallScope]): Groups that stay.
    """
    plan = plan_uninstall(GenericFilesystem(), roots, keep)
    assert not plan.problems
    assert not plan.steps
    report = remove_targets(GenericFilesystem(), roots, plan.targets)
    assert not report.problems
    assert not report.steps


def test_everything_goes_including_empty_roots(roots: SystemRoots) -> None:
    """Remove all groups and the roots, but not the user's own parent folders.

    Args:
        roots (SystemRoots): Installed roots.
    """
    _uninstall(roots, set())
    assert not any(root.exists() for root in roots)
    assert all(root.parent.is_dir() for root in roots)


@pytest.mark.parametrize(
    ("scope", "survivors"),
    [
        (UninstallScope.DATABASE, ["postgres", "postgres/data", "postgres/data/file"]),
        (UninstallScope.LAB, ["lab", "lab/file"]),
        (UninstallScope.CONFIG, ["reactor", "reactor/policy.toml"]),
    ],
)
def test_kept_group_survives_alone(roots: SystemRoots, scope: UninstallScope, survivors: list[str]) -> None:
    """Leave exactly the kept group under the data root.

    Args:
        roots (SystemRoots): Installed roots.
        scope (UninstallScope): Group to keep.
        survivors (list[str]): Expected paths under the data root.
    """
    (roots.data / "reactor/admin-install.sh").touch()
    _uninstall(roots, {scope})
    assert sorted(path.relative_to(roots.data).as_posix() for path in roots.data.rglob("*")) == survivors
    assert roots.config_file.exists() is (scope is UninstallScope.CONFIG)


def test_unmanaged_files_stay(roots: SystemRoots) -> None:
    """Leave an operator's file and the root that holds it.

    Args:
        roots (SystemRoots): Installed roots.
    """
    note = roots.config / "notes.md"
    note.touch()
    _uninstall(roots, set())
    assert list(roots.config.iterdir()) == [note]


def test_links_are_never_followed(roots: SystemRoots, tmp_path: Path) -> None:
    """Remove links inside managed folders and a linked lychd.toml without touching their targets.

    Args:
        roots (SystemRoots): Installed roots.
        tmp_path (Path): Holds the link targets.
    """
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "file").touch()
    settings = tmp_path / "dotfiles.toml"
    roots.config_file.rename(settings)
    roots.config_file.symlink_to(settings)
    (roots.data / "core/link").symlink_to(outside, target_is_directory=True)

    _uninstall(roots, set())

    assert settings.is_file()
    assert (outside / "file").is_file()


@pytest.mark.parametrize("name", ["core", "postgres"])
def test_linked_folder_is_refused(roots: SystemRoots, tmp_path: Path, name: str) -> None:
    """Refuse when a managed folder or its parent was replaced by a link.

    Args:
        roots (SystemRoots): Installed roots.
        tmp_path (Path): Receives the real folder.
        name (str): Folder to replace.
    """
    (roots.data / name).rename(tmp_path / "moved")
    (roots.data / name).symlink_to(tmp_path / "moved", target_is_directory=True)
    assert plan_uninstall(GenericFilesystem(), roots, set()).problems


def test_link_created_after_the_plan_is_refused(roots: SystemRoots, tmp_path: Path) -> None:
    """Check each target again before removal.

    Args:
        roots (SystemRoots): Installed roots.
        tmp_path (Path): Receives the real folder.
    """
    plan = plan_uninstall(GenericFilesystem(), roots, set())
    (roots.data / "core").rename(tmp_path / "moved")
    (roots.data / "core").symlink_to(tmp_path / "moved", target_is_directory=True)

    report = remove_targets(GenericFilesystem(), roots, plan.targets)

    assert report.problems
    assert (tmp_path / "moved/file").is_file()
    assert not (roots.data / "postgres").exists()


def test_mounts_and_subvolumes_are_refused(roots: SystemRoots, monkeypatch: pytest.MonkeyPatch) -> None:
    """Refuse a mount and an unexpected subvolume, and accept the expected subvolumes.

    Args:
        roots (SystemRoots): Installed roots.
        monkeypatch (pytest.MonkeyPatch): Simulates mounts and subvolumes.
    """
    filesystem = GenericFilesystem()
    snapshot = roots.data / "postgres/snapshots/one"
    snapshot.mkdir()
    subvolumes = {roots.data / "postgres/data", snapshot}
    monkeypatch.setattr(filesystem, "is_subvolume", lambda path: path in subvolumes)  # pyright: ignore[reportUnknownArgumentType, reportUnknownLambdaType]
    assert not plan_uninstall(filesystem, roots, set()).problems

    access = os.access
    with monkeypatch.context() as patch:
        patch.setattr(os, "access", lambda path, mode: path != snapshot and access(path, mode))  # pyright: ignore[reportUnknownArgumentType, reportUnknownLambdaType]
        (problem,) = plan_uninstall(filesystem, roots, set()).problems
    assert f"btrfs property set {snapshot} ro false" in problem

    nested = roots.data / "core/nested"
    nested.mkdir()
    subvolumes.add(nested)
    (problem,) = plan_uninstall(filesystem, roots, set()).problems
    assert "unexpected Btrfs subvolume" in problem

    subvolumes.remove(nested)
    monkeypatch.setattr(filesystem, "mount_points", Mock(return_value=(Path("/"), nested.resolve())))
    (problem,) = plan_uninstall(filesystem, roots, set()).problems
    assert "contains a mount" in problem


def test_cache_root_over_the_data_root_is_refused(tmp_path: Path) -> None:
    """Never delete the database through a cache folder that contains it.

    Args:
        tmp_path (Path): Temporary directory.
    """
    shared = tmp_path / "lychd"
    roots = SystemRoots(shared, shared, shared)
    install_layout(GenericFilesystem(), roots, seed_codex)

    assert plan_uninstall(GenericFilesystem(), roots, {UninstallScope.DATABASE}).problems
    assert not plan_uninstall(GenericFilesystem(), roots, {UninstallScope.CACHE}).problems


def test_foreign_files_need_an_admin_first(roots: SystemRoots, monkeypatch: pytest.MonkeyPatch) -> None:
    """Hand files over to the user instead of deleting them as root.

    Args:
        roots (SystemRoots): Installed roots.
        monkeypatch (pytest.MonkeyPatch): Simulates another owner.
    """
    locked = roots.data / "core/locked"
    locked.mkdir()
    (locked / "file").touch()
    access = os.access
    monkeypatch.setattr(os, "access", lambda path, mode: path != locked and access(path, mode))  # pyright: ignore[reportUnknownArgumentType, reportUnknownLambdaType]
    (problem,) = plan_uninstall(GenericFilesystem(), roots, set()).problems
    assert "chmod" in problem

    monkeypatch.setattr(os, "getuid", Mock(return_value=os.getuid() + 1))
    plan = plan_uninstall(GenericFilesystem(), roots, set())
    (step,) = plan.steps
    assert step.command[:3] == ("chown", "-R", "-h")
    assert step.command[-1] == str(roots.data / "core")
    assert not plan.problems
