"""Verify native catalog launch, output bounds, and process-group cleanup."""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from lychd.system.processes import native_process_supported, resolve_system_executable, run_process

pytestmark = pytest.mark.unit
requires_native = pytest.mark.skipif(not native_process_supported(), reason="Linux process groups required")


@requires_native
def test_system_executable_ignores_path_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Resolve catalog executables through OS directories when the caller's PATH is overridden.

    Args:
        monkeypatch (pytest.MonkeyPatch): Fixture restoring PATH after the check.
        tmp_path (Path): Empty directory used as the caller's PATH.
    """
    monkeypatch.setenv("PATH", str(tmp_path))
    executable = resolve_system_executable("true")

    assert executable is not None
    assert executable.is_absolute()
    assert executable.parent != tmp_path
    assert resolve_system_executable(str(executable)) is None


@requires_native
def test_captures_exit_status_and_bounds_each_stream(tmp_path: Path) -> None:
    """Keep the prefix of each stream while draining output larger than the pipe buffers.

    Args:
        tmp_path (Path): Working directory for the process.
    """
    script = (
        "import os, sys\n"
        "sys.stdout.buffer.write(os.environ['JOB_TEST'].encode() * 400_000)\n"
        "sys.stderr.buffer.write(b'!' * 400_000)\n"
        "sys.exit(7)"
    )
    output = run_process(
        (sys.executable, "-c", script),
        cwd=tmp_path,
        env={"JOB_TEST": "x"},
        timeout_seconds=5,
        max_output_bytes=32,
    )

    assert output.stdout == "x" * 32
    assert output.stderr == "!" * 32
    assert output.exit_code == 7
    assert output.truncated
    assert not output.timed_out


@requires_native
@pytest.mark.parametrize("leader_waits", [False, True])
def test_stops_descendant_after_leader_exits_or_times_out(tmp_path: Path, *, leader_waits: bool) -> None:
    """Verify group cleanup both after a natural leader exit and on a timeout.

    Args:
        tmp_path (Path): Working directory for the process.
        leader_waits (bool): Whether the leader remains active after starting its child.
    """
    script = (
        "import subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(10)'], "
        "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
        "print(child.pid, flush=True)\n"
        "if sys.argv[1] == 'True':\n"
        "    time.sleep(10)"
    )
    output = run_process(
        (sys.executable, "-c", script, str(leader_waits)),
        cwd=tmp_path,
        env={},
        timeout_seconds=1 if leader_waits else 5,
        max_output_bytes=64,
    )

    assert output.timed_out == leader_waits
    assert output.exit_code < 0 if leader_waits else output.exit_code == 0
    child_status = Path("/proc", str(int(output.stdout)), "stat")
    try:
        status = child_status.read_bytes()
    except (FileNotFoundError, ProcessLookupError):
        return
    assert status.rpartition(b")")[2].split()[0] in {b"Z", b"X"}


def test_unavailable_platform_does_not_launch(tmp_path: Path) -> None:
    """Reject the launch before spawning when the process group cannot be managed.

    Args:
        tmp_path (Path): Proposed working directory for the process.
    """
    with (
        patch("lychd.system.processes.native_process_supported", return_value=False),
        patch("lychd.system.processes.subprocess.Popen") as launch,
        pytest.raises(NotImplementedError, match="requires Linux process-group tracking"),
    ):
        run_process((sys.executable,), cwd=tmp_path, env={}, timeout_seconds=1, max_output_bytes=32)

    launch.assert_not_called()
