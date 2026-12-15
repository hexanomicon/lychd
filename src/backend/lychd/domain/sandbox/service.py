"""Run an approved native command through Vessel Restrictions and the system launcher."""

from collections.abc import Sequence
from pathlib import Path

from lychd.config.components.sandbox import ExecutionSettings
from lychd.domain.sandbox.execution.arguments import CommandDeniedError, check_command
from lychd.domain.sandbox.paths.guard import check_access
from lychd.domain.sandbox.paths.policy import AccessPolicy
from lychd.system.processes import ProcessOutput, native_process_supported, resolve_system_executable, run_process


def run_command(
    policy: AccessPolicy,
    settings: ExecutionSettings,
    argv: Sequence[str],
    *,
    cwd: Path,
) -> ProcessOutput:
    """Run a trusted catalog program under an approved native profile.

    Args:
        policy (AccessPolicy): The approved filesystem rules for the job.
        settings (ExecutionSettings): The approved execution environment and limits.
        argv (Sequence[str]): Command name and literal arguments.
        cwd (Path): Existing working directory inside an approved root.

    Returns:
        ProcessOutput: Checked command's exit status and capped output.

    Raises:
        CommandDeniedError: The command, arguments, or selected launcher are unavailable.
        PermissionError: The profile denies access to the working directory.
        OSError: Launch, I/O, or cleanup fails.
    """
    command = check_command(settings, argv)
    if settings.mode != "native" or settings.sandbox != "none" or not native_process_supported():
        msg = "The approved launcher or confinement is unavailable."
        raise CommandDeniedError(msg)
    workdir = check_access(policy, cwd)
    executable = resolve_system_executable(command[0])
    if executable is None:
        msg = f"The approved executable {command[0]} is not installed."
        raise CommandDeniedError(msg)
    return run_process(
        (str(executable), *command[1:]),
        cwd=workdir,
        env={"LANG": "C"},
        timeout_seconds=settings.timeout_seconds,
        max_output_bytes=settings.max_output_bytes,
    )
