"""Spawn an already-checked command: the `Executor` strategy and `get_executor`.

An executor only starts the process and collects its output. It never decides whether a command
is allowed: `Sandbox.run` checks the command, its paths and its working folder first. Keeping the
two apart lets an OS sandbox such as nono replace `DirectExecutor` without touching the checks.

To add a backend: write a class that satisfies `Executor`, add its name to
`lychd.config.settings.SandboxBackend`, and register it in `_EXECUTORS`. A backend that cannot
verify its restrictions on this host must raise when constructed, never fall back to running
commands directly (see the Security covenant).
"""

import os
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import IO, Final, Protocol

from lychd.config.settings import SandboxBackend
from lychd.domain.sandbox.schemas import Limits, ProcessOutput


class Executor(Protocol):
    """Start one process and report what it produced."""

    def run(self, command: Sequence[str], cwd: Path, env: Mapping[str, str], limits: Limits) -> ProcessOutput:
        """Run a command that has already passed every check.

        Args:
            command: The absolute executable followed by its arguments.
            cwd: The resolved working folder.
            env: The complete environment for the process.
            limits: Time limit and output cap.

        Returns:
            The exit status and capped output.
        """
        ...


def _read_capped(stream: IO[bytes], limit: int) -> tuple[str, bool]:
    """Read the start of a captured output stream.

    Args:
        stream: A temporary file holding the output.
        limit: The most bytes to keep.

    Returns:
        The decoded text, and whether the stream was longer than `limit`.
    """
    stream.seek(0)
    data = stream.read(limit + 1)
    return data[:limit].decode("utf-8", errors="replace"), len(data) > limit


def _stop(process: subprocess.Popen[bytes]) -> None:
    """Kill a process and every process it started, then wait for it.

    Args:
        process: A process started in its own session.
    """
    if sys.platform == "win32":
        process.kill()
    else:
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()


class DirectExecutor:
    """Run the command as a normal child process, with no OS sandbox.

    The process gets no input, its own session (so the whole tree can be stopped at the time
    limit), and output captured in temporary files so a large output cannot fill memory.
    """

    def run(self, command: Sequence[str], cwd: Path, env: Mapping[str, str], limits: Limits) -> ProcessOutput:
        """Run the command and wait for it, stopping it at the time limit.

        Args:
            command: The absolute executable followed by its arguments.
            cwd: The resolved working folder.
            env: The complete environment for the process.
            limits: Time limit and output cap.

        Returns:
            The exit status, or None with `timed_out` set, and capped output.
        """
        started = time.monotonic()
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            process = subprocess.Popen(  # noqa: S603 - executable resolved from the catalog, no shell, arguments checked
                list(command),
                cwd=cwd,
                env=dict(env),
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                start_new_session=True,
            )
            try:
                exit_code: int | None = process.wait(timeout=limits.timeout_seconds)
                timed_out = False
            except subprocess.TimeoutExpired:
                _stop(process)
                exit_code, timed_out = None, True
            out, out_cut = _read_capped(stdout, limits.max_output_bytes)
            err, err_cut = _read_capped(stderr, limits.max_output_bytes)
        return ProcessOutput(
            exit_code=exit_code,
            stdout=out,
            stderr=err,
            truncated=out_cut or err_cut,
            timed_out=timed_out,
            duration_seconds=time.monotonic() - started,
        )


_EXECUTORS: Final[dict[SandboxBackend, Callable[[], Executor]]] = {"none": DirectExecutor}


def get_executor(backend: SandboxBackend) -> Executor:
    """Create the executor for a configured sandbox backend.

    Args:
        backend: The `execution.sandbox` setting.

    Returns:
        A new executor for that backend.
    """
    return _EXECUTORS[backend]()
