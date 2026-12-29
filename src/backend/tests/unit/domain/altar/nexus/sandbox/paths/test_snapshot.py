"""Verify what Nexus Paths reports about the operator's paths and LychD's own."""

import os
from datetime import UTC, datetime
from pathlib import Path

import pytest
from msgspec import UNSET

from lychd.config.settings import CodexMode, LychdSettings
from lychd.domain.altar.nexus.sandbox.paths.schemas import PathEntry
from lychd.domain.altar.nexus.sandbox.paths.snapshot import build_snapshot
from lychd.system.paths import SystemPaths


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Use a temporary home directory.

    Args:
        tmp_path (Path): Temporary parent directory.
        monkeypatch (pytest.MonkeyPatch): Redirects the home directory on every platform.

    Returns:
        Path: The home directory with links resolved, as the snapshot reports it.
    """
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    return tmp_path.resolve()


def _entries(settings: LychdSettings, home: Path, mode: CodexMode = "locked") -> dict[str, PathEntry]:
    """Build a snapshot for an installation inside the temporary home.

    Args:
        settings (LychdSettings): Settings that hold the operator's paths.
        home (Path): Temporary home directory.
        mode (CodexMode): Codex mode to report.

    Returns:
        dict[str, PathEntry]: Entries by name, in display order.
    """
    paths = SystemPaths(home / "config", home / "data", home / "cache")
    snapshot = build_snapshot(settings, paths, mode=mode, loaded_at=datetime.now(UTC))
    assert snapshot.home == str(home)
    return {entry.name: entry for entry in snapshot.entries}


@pytest.mark.unit
def test_operator_paths_show_kind_access_and_presence(home: Path) -> None:
    """Mark folders with a separator, keep the stricter of two rules, and report a path that is gone.

    Args:
        home (Path): Temporary home directory.
    """
    (home / "site" / "posts").mkdir(parents=True)
    note = home / "note.txt"
    note.touch()
    entries = _entries(
        LychdSettings(
            library_sources=[note, home / "gone", home / "site" / "posts"],
            work_sources=[home / "site", home / "site" / "posts"],
        ),
        home,
    )

    operator = [entry for entry in entries.values() if entry.owner == "operator"]
    assert [(entry.name, entry.access, entry.status) for entry in operator] == [
        ("gone", "read-only", "missing"),
        ("note.txt", "read-only", "active"),
        ("site", "read-write", "active"),
        ("posts", "read-only", "active"),
    ]
    assert entries["site"].path == str(Path("~/site")) + os.sep
    assert entries["site"].resolved_path == str(home / "site") + os.sep
    assert entries["note.txt"].resolved_path == str(note)


@pytest.mark.unit
def test_a_link_and_its_target_are_one_entry(home: Path) -> None:
    """Report the folder behind a link once, because Altar identifies an entry by its resolved path.

    Args:
        home (Path): Temporary home directory.
    """
    target = home / "target"
    target.mkdir()
    link = home / "link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("This account cannot create symlinks.")

    entries = _entries(LychdSettings(library_sources=[link, target]), home)

    assert [entry.name for entry in entries.values() if entry.owner == "operator"] == ["target"]


@pytest.mark.unit
def test_lychd_paths_follow_the_codex_mode(home: Path) -> None:
    """Keep private data closed in both modes and warn when Vessel can write its own settings.

    Args:
        home (Path): Temporary home directory.
    """
    locked = _entries(LychdSettings(), home)
    writable = _entries(LychdSettings(), home, "writable")

    for entries in (locked, writable):
        assert {name for name, entry in entries.items() if entry.access == "closed"} == {"Database", "Host approvals"}
        assert [name for name, entry in entries.items() if entry.write_protected is True] == ["Settings (Codex)"]
    assert locked["Settings (Codex)"].access == "read-only"
    assert locked["Settings (Codex)"].warning is UNSET
    assert writable["Settings (Codex)"].access == "read-write"
    assert writable["Settings (Codex)"].warning is not UNSET
