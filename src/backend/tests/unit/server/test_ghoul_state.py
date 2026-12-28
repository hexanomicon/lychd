"""Verify the file through which the supervisor reports the Ghoul to the HTTP process."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lychd.server.ghoul_state import (
    STATE_FILENAME,
    GhoulPhase,
    GhoulState,
    default_state_dir,
    is_operational,
    read_state,
    write_state,
)


@pytest.mark.unit
def test_written_state_reads_back_unchanged(tmp_path: Path) -> None:
    """Return the same phase, timestamp and restart count that were written."""
    state = GhoulState(GhoulPhase.RUNNING, updated_at=1234.5, restarts=2)

    write_state(state, tmp_path)

    assert read_state(tmp_path) == state


@pytest.mark.unit
def test_writing_creates_the_folder_and_leaves_no_temporary_file(tmp_path: Path) -> None:
    """Create a missing folder and keep only the finished file in it."""
    directory = tmp_path / "run" / "lychd"

    write_state(GhoulState(GhoulPhase.STARTING, updated_at=1.0), directory)
    write_state(GhoulState(GhoulPhase.RUNNING, updated_at=2.0), directory)

    assert [path.name for path in directory.iterdir()] == [STATE_FILENAME]


@pytest.mark.unit
def test_missing_file_reads_as_none(tmp_path: Path) -> None:
    """Treat a Ghoul that never reported as not operational, not as an error."""
    assert read_state(tmp_path) is None


@pytest.mark.unit
@pytest.mark.parametrize(
    "content",
    ["", "not json", "[]", '{"phase": "running"}', '{"phase": "sleeping", "updated_at": 1, "restarts": 0}'],
)
def test_damaged_file_reads_as_none(tmp_path: Path, content: str) -> None:
    """Ignore a file that is empty, not JSON, incomplete or names an unknown phase."""
    (tmp_path / STATE_FILENAME).write_text(content, encoding="utf-8")

    assert read_state(tmp_path) is None


@pytest.mark.unit
def test_failed_write_removes_its_temporary_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Clean up when the final rename fails, and let the error reach the caller."""

    def refuse(_self: Path, _target: Path) -> Path:
        message = "disk full"
        raise OSError(message)

    monkeypatch.setattr(Path, "replace", refuse)

    with pytest.raises(OSError, match="disk full"):
        write_state(GhoulState(GhoulPhase.RUNNING, updated_at=1.0), tmp_path)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
def test_only_a_fresh_running_state_is_operational() -> None:
    """Count the Ghoul only when it runs and the heartbeat is recent."""
    running = GhoulState(GhoulPhase.RUNNING, updated_at=100.0)

    assert is_operational(running, now=110.0, max_age=30.0)
    assert not is_operational(running, now=131.0, max_age=30.0)
    assert not is_operational(GhoulState(GhoulPhase.RESTARTING, updated_at=100.0), now=101.0)
    assert not is_operational(GhoulState(GhoulPhase.STOPPING, updated_at=100.0), now=101.0)
    assert not is_operational(GhoulState(GhoulPhase.FAILED, updated_at=100.0), now=101.0)
    assert not is_operational(None, now=101.0)


@pytest.mark.unit
def test_operational_check_uses_the_clock_when_no_time_is_given() -> None:
    """Compare with the current time by default."""
    import time

    assert is_operational(GhoulState(GhoulPhase.RUNNING, updated_at=time.time()))
    assert not is_operational(GhoulState(GhoulPhase.RUNNING, updated_at=time.time() - 3600))


@pytest.mark.unit
def test_state_file_is_plain_json(tmp_path: Path) -> None:
    """Keep the format simple enough to inspect by hand."""
    write_state(GhoulState(GhoulPhase.RUNNING, updated_at=5.0, restarts=1), tmp_path)

    assert json.loads((tmp_path / STATE_FILENAME).read_text(encoding="utf-8")) == {
        "phase": "running",
        "updated_at": 5.0,
        "restarts": 1,
    }


@pytest.mark.unit
def test_default_folder_is_inside_the_temporary_directory() -> None:
    """Use a folder that a non-root container user can write."""
    assert default_state_dir().name == "lychd"
