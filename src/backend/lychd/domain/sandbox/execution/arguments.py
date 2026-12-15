"""Use check_command to accept only approved, fixed-purpose commands and arguments."""

from collections.abc import Sequence

from lychd.config.components.sandbox import ExecutionSettings


class CommandDeniedError(PermissionError):
    """The command or its arguments fall outside the approved profile."""


def check_command(settings: ExecutionSettings, argv: Sequence[str]) -> tuple[str, ...]:
    """Validate arguments for a trusted command that only returns output.

    Args:
        settings (ExecutionSettings): The approved execution profile.
        argv (Sequence[str]): Command name followed by its literal arguments.

    Returns:
        tuple[str, ...]: The checked command and arguments.

    Raises:
        CommandDeniedError: The command is absent, unapproved, or takes different arguments.
    """
    command = tuple(argv)
    if not command or command[0] not in settings.allowed_commands:
        msg = "The command is not approved in this profile."
        raise CommandDeniedError(msg)
    # Only echo takes operands. Keep the arguments literal and valid for execve.
    if (command[0] != "echo" and len(command) != 1) or any("\0" in arg for arg in command):
        msg = "The command arguments are invalid."
        raise CommandDeniedError(msg)
    return command
