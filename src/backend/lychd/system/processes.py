"""Run finite native catalog jobs with bounded output and Linux process-group cleanup.

Use ``native_process_supported`` to check availability, ``resolve_system_executable`` to
resolve a system catalog entry, and ``run_process`` to run it. A native process group
provides lifecycle management for trusted jobs that keep their descendants in the group.
"""

import math
import os
import selectors
import shutil
import signal
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Final, cast

_POLL_INTERVAL_SECONDS: Final = 0.025
_STOP_TIMEOUT_SECONDS: Final = 1.0
_READ_SIZE: Final = 16 * 1024
_PROC: Final = Path("/proc")
_UNSUPPORTED: Final = "Native process launch requires Linux process-group tracking."


@dataclass(frozen=True, slots=True)
class ProcessOutput:
    """Exit status and bounded UTF-8 output for a completed native job."""

    exit_code: int
    stdout: str
    stderr: str
    timed_out: bool
    truncated: bool
    duration_seconds: float


def native_process_supported() -> bool:
    """Check whether the Linux process-group launcher is available.

    Returns:
        bool: Whether this host exposes procfs and preserves child exit status.
    """
    if sys.platform != "linux" or signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL:
        return False
    try:
        # Group IDs passed to killpg and read from procfs must refer to the same PID namespace.
        return (_PROC / "self").readlink() == Path(str(os.getpid())) and (_PROC / "self" / "stat").is_file()
    except OSError:
        return False


def resolve_system_executable(name: str) -> Path | None:
    """Find a catalog executable through the operating system's default search directories.

    Args:
        name (str): A single executable basename from the trusted catalog.

    Returns:
        Path | None: Absolute executable path, or None if the basename is invalid, the
            binary is unavailable, or native launch is unsupported.
    """
    if not name or Path(name).name != name or name in {".", ".."} or not native_process_supported():
        return None
    executable = shutil.which(name, path=os.defpath)
    return Path(executable) if executable is not None else None


def _leader_exited(pid: int) -> bool:
    """Read the exit status without releasing ownership of the process group ID.

    Args:
        pid (int): ID of the caller's unreaped child process and group leader.

    Returns:
        bool: Whether the process has exited.

    Raises:
        ChildProcessError: The caller no longer owns the child.
        NotImplementedError: Linux process-group tracking is unavailable.
    """
    if sys.platform != "linux":
        raise NotImplementedError(_UNSUPPORTED)
    return os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None


def _group_running(group_id: int) -> bool:
    """Find any live process in the job's group using Linux process status.

    Args:
        group_id (int): Group ID reserved by the caller's unreaped child process.

    Returns:
        bool: Whether a group member can still run. Exited members awaiting reaping
            cannot run, so they do not prevent shutdown from completing.

    Raises:
        OSError: The current process cannot inspect procfs.
    """
    for entry in _PROC.iterdir():
        if not entry.name.isdecimal():
            continue
        try:
            record = (entry / "stat").read_bytes()
        except (FileNotFoundError, ProcessLookupError):
            continue
        # A process name can itself contain parentheses and spaces.
        state, _, group = record.rpartition(b")")[2].split()[:3]
        if state not in {b"Z", b"X"} and int(group) == group_id:
            return True
    return False


def _stop_group(process: subprocess.Popen[bytes]) -> None:
    """Stop the group and reap its leader within a separate cleanup budget.

    Args:
        process (subprocess.Popen[bytes]): The caller's unique child and process group leader.

    Raises:
        OSError: The caller lost ownership of the group or cannot stop or inspect it.
        NotImplementedError: Linux process-group tracking is unavailable.
        TimeoutError: A group member was still running after the cleanup budget.
        subprocess.TimeoutExpired: The leader could not be reaped within the cleanup budget.
    """
    if sys.platform != "linux":
        raise NotImplementedError(_UNSUPPORTED)
    _leader_exited(process.pid)
    deadline = time.monotonic() + _STOP_TIMEOUT_SECONDS
    try:
        while True:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                break
            if not _group_running(process.pid):
                break
            if time.monotonic() >= deadline:
                msg = "The native process group did not stop."
                raise TimeoutError(msg)
            time.sleep(_POLL_INTERVAL_SECONDS)
    finally:
        process.wait(timeout=max(0.0, deadline - time.monotonic()))


def _collect_output(
    selector: selectors.BaseSelector,
    output: dict[int, bytearray],
    max_output_bytes: int,
    wait_seconds: float,
) -> bool:
    """Drain ready output while retaining only the configured bytes per stream.

    Args:
        selector (selectors.BaseSelector): Selector for the job's nonblocking pipes.
        output (dict[int, bytearray]): Bounded output buffer per file descriptor.
        max_output_bytes (int): Maximum bytes stored per stream.
        wait_seconds (float): Maximum time to wait for readable output in this pass.

    Returns:
        bool: Whether this pass discarded any bytes past the capture limit.
    """
    deadline = time.monotonic() + wait_seconds
    truncated = False
    while (remaining_seconds := deadline - time.monotonic()) > 0:
        ready = selector.select(remaining_seconds)
        if not ready:
            break
        for key, _ in ready:
            chunk = os.read(key.fd, _READ_SIZE)
            if not chunk:
                selector.unregister(key.fd)
                continue
            available_bytes = max_output_bytes - len(output[key.fd])
            output[key.fd].extend(chunk[:available_bytes])
            truncated = truncated or len(chunk) > available_bytes
    return truncated


def run_process(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Mapping[str, str],
    timeout_seconds: float,
    max_output_bytes: int,
) -> ProcessOutput:
    """Run a trusted catalog command directly and terminate its group before returning.

    The command runs with the caller's OS privileges and must keep all descendants in
    its group and visible to the caller in procfs. The caller supplies the approved executable,
    arguments, working directory, and complete child environment. Output stays in memory
    up to the per-stream limit.

    Args:
        command (Sequence[str]): Absolute executable path followed by its separate arguments.
        cwd (Path): Approved absolute working directory.
        env (Mapping[str, str]): Complete child environment.
        timeout_seconds (float): Positive finite runtime budget before termination begins.
        max_output_bytes (int): Maximum bytes returned per output stream, before decoding.

    Returns:
        ProcessOutput: Leader exit status, UTF-8 output with replacement for invalid bytes,
            timeout and truncation flags, and duration including group teardown.

    Raises:
        ValueError: A path or limit is invalid.
        NotImplementedError: Native launch is unavailable on the current host.
        OSError: The job could not be launched or the process group could not be stopped.
        subprocess.TimeoutExpired: The leader could not be reaped within the cleanup budget.
    """
    if not native_process_supported():
        raise NotImplementedError(_UNSUPPORTED)
    if not command or not Path(command[0]).is_absolute() or not cwd.is_absolute():
        msg = "Native jobs require an absolute executable and working directory."
        raise ValueError(msg)
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0 or max_output_bytes < 0:
        msg = "Native jobs require a positive finite timeout and a nonnegative output limit."
        raise ValueError(msg)

    start = time.monotonic()
    with selectors.DefaultSelector() as selector:
        process = subprocess.Popen(  # noqa: S603 - The caller supplies a trusted catalog command.
            command,
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
        )
        # Popen supplies the two streams because both were explicitly configured as PIPE.
        with cast("IO[bytes]", process.stdout) as stdout, cast("IO[bytes]", process.stderr) as stderr:
            try:
                output = {stdout.fileno(): bytearray(), stderr.fileno(): bytearray()}
                for descriptor in output:
                    os.set_blocking(descriptor, False)
                    selector.register(descriptor, selectors.EVENT_READ)

                truncated = timed_out = False
                deadline = start + timeout_seconds
                while not _leader_exited(process.pid):
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        timed_out = True
                        break
                    delay = min(remaining, _POLL_INTERVAL_SECONDS)
                    truncated = _collect_output(selector, output, max_output_bytes, delay) or truncated
            finally:
                _stop_group(process)

            truncated = _collect_output(selector, output, max_output_bytes, _POLL_INTERVAL_SECONDS) or truncated
            return ProcessOutput(
                exit_code=process.returncode,
                stdout=output[stdout.fileno()].decode("utf-8", errors="replace"),
                stderr=output[stderr.fileno()].decode("utf-8", errors="replace"),
                timed_out=timed_out,
                truncated=truncated,
                duration_seconds=time.monotonic() - start,
            )
