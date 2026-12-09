"""Verify `Sandbox.run`: allowed commands run, refused ones never reach the executor."""

import os
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from shutil import which

import pytest

from lychd.config.settings import ExecutionSettings
from lychd.domain.sandbox.errors import AccessDeniedError, CommandDeniedError
from lychd.domain.sandbox.executor import DirectExecutor, get_executor
from lychd.domain.sandbox.schemas import Limits, ProcessOutput
from lychd.domain.sandbox.service import SYSTEM_PATH, Sandbox
from tests.conftest import SandboxLayout


class RecordingExecutor:
    """An executor that records each command instead of running it."""

    def __init__(self) -> None:
        """Start with no recorded commands."""
        self.commands: list[list[str]] = []

    def run(  # same signature as the Executor protocol
        self,
        command: Sequence[str],
        cwd: Path,  # noqa: ARG002
        env: Mapping[str, str],  # noqa: ARG002
        limits: Limits,  # noqa: ARG002
    ) -> ProcessOutput:
        """Record the command and report success.

        Args:
            command: The executable and arguments.
            cwd: The working folder.
            env: The environment.
            limits: Time limit and output cap.

        Returns:
            An empty successful result.
        """
        self.commands.append(list(command))
        return ProcessOutput(0, "", "", truncated=False, timed_out=False, duration_seconds=0.0)


def _with(sandbox: Sandbox, execution: ExecutionSettings) -> Sandbox:
    """Copy a sandbox with other execution settings.

    Args:
        sandbox: The sandbox to copy.
        execution: The settings to use instead.

    Returns:
        The copy.
    """
    return replace(sandbox, execution=execution)


@pytest.mark.unit
def test_default_backend_runs_commands_directly() -> None:
    """Pick the direct executor for `sandbox = "none"`."""
    assert isinstance(get_executor("none"), DirectExecutor)


@pytest.mark.unit
def test_refused_command_never_reaches_the_executor(sandbox_layout: SandboxLayout) -> None:
    """Check before spawning: a refused command is never handed to the executor."""
    executor = RecordingExecutor()
    sandbox = replace(sandbox_layout.sandbox, executor=executor)

    with pytest.raises(AccessDeniedError):
        sandbox.run(["cat", str(sandbox_layout.outside / "secret.txt")])
    with pytest.raises(CommandDeniedError):
        sandbox.run(["rm", "-rf", "."])
    sandbox.run(["ls"])

    assert executor.commands == [[which("ls", path=SYSTEM_PATH)]]


@pytest.mark.integration
def test_command_runs_in_the_workspace_by_default(sandbox_layout: SandboxLayout) -> None:
    """Create the workspace and run `mkdir` and `ls` there."""
    sandbox = sandbox_layout.sandbox

    made = sandbox.run(["mkdir", "reports"])
    listed = sandbox.run(["ls"])

    assert made.output.exit_code == 0
    assert made.cwd == sandbox.policy.workspace
    assert (sandbox.policy.workspace / "reports").is_dir()
    assert listed.output.stdout.split() == ["reports"]


@pytest.mark.integration
def test_command_reads_a_library_file(sandbox_layout: SandboxLayout) -> None:
    """Run `grep -c` on a read-only library file."""
    result = sandbox_layout.sandbox.run(["grep", "-c", "alpha", str(sandbox_layout.library / "notes.txt")])
    assert (result.output.exit_code, result.output.stdout.strip()) == (0, "2")


@pytest.mark.integration
def test_refused_command_creates_nothing(sandbox_layout: SandboxLayout) -> None:
    """Refuse `touch` in an outside folder before it can create the file."""
    target = sandbox_layout.outside / "planted.txt"
    with pytest.raises(AccessDeniedError):
        sandbox_layout.sandbox.run(["touch", str(target)])
    assert not target.exists()


@pytest.mark.integration
def test_working_folder_must_be_shared(sandbox_layout: SandboxLayout) -> None:
    """Refuse to run in a folder outside the shared ones."""
    with pytest.raises(AccessDeniedError):
        sandbox_layout.sandbox.run(["ls"], cwd=sandbox_layout.outside)


@pytest.mark.integration
def test_output_is_capped(sandbox_layout: SandboxLayout) -> None:
    """Cut output at max_output_bytes and say so."""
    big = sandbox_layout.crypt / "big.txt"
    big.write_text("x" * 5000, encoding="utf-8")

    result = _with(sandbox_layout.sandbox, ExecutionSettings(max_output_bytes=1024)).run(["cat", str(big)])

    assert result.output.truncated is True
    assert len(result.output.stdout) == 1024


@pytest.mark.integration
@pytest.mark.slow
def test_command_is_stopped_at_the_time_limit(sandbox_layout: SandboxLayout) -> None:
    """Stop `cat` blocked on a FIFO when the time limit passes."""
    fifo = sandbox_layout.crypt / "pipe"
    os.mkfifo(fifo)

    result = _with(sandbox_layout.sandbox, ExecutionSettings(timeout_seconds=1)).run(
        ["cat", str(fifo)], cwd=sandbox_layout.crypt
    )

    assert result.output.timed_out is True
    assert result.output.exit_code is None
