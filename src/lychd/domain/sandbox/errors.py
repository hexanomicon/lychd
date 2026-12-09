"""Errors the sandbox raises when it refuses a request.

Catch `SandboxDeniedError` to handle every refusal in one place. Each subclass says what was
refused and why, in words the agent and the operator can read.

    SandboxDeniedError
    ├── AccessDeniedError       a path is outside the shared folders, closed, or read-only
    └── CommandDeniedError      a command is unknown, switched off, or not installed
        └── OptionDeniedError   an allowed command used a refused option

The operator's own requests to change grants fail differently, because they are invalid input
rather than refused agent actions:

    GrantRefusedError           the folder cannot be shared (missing, the whole disk, closed)
    └── GrantOverriddenError    an environment variable overrides lychd.toml, so it would not apply
"""

from pathlib import Path

from lychd.domain.sandbox.schemas import Access


class SandboxDeniedError(PermissionError):
    """The sandbox refused a request.

    Attributes:
        subject: What was refused: a path, a command or an option.
        reason: Why it was refused.
    """

    def __init__(self, subject: str, reason: str, message: str) -> None:
        """Record what was refused and why.

        Args:
            subject: What was refused.
            reason: A short explanation.
            message: The full error message.
        """
        self.subject = subject
        self.reason = reason
        super().__init__(message)


class AccessDeniedError(SandboxDeniedError):
    """The agent asked for access to a path the policy does not grant."""

    def __init__(self, path: Path | str, needed: Access, reason: str) -> None:
        """Record the refused path.

        Args:
            path: The path as requested.
            needed: The access that was needed.
            reason: A short explanation.
        """
        self.path = str(path)
        self.needed = needed
        super().__init__(self.path, reason, f"{needed} access denied for {self.path}: {reason}")


class CommandDeniedError(SandboxDeniedError):
    """The command is not allowed or cannot run."""

    def __init__(self, command: str, reason: str) -> None:
        """Record the refused command.

        Args:
            command: The command name, or the command and option for `OptionDeniedError`.
            reason: A short explanation.
        """
        self.command = command
        super().__init__(command, reason, f"command denied: {command}: {reason}")


class OptionDeniedError(CommandDeniedError):
    """The command is allowed, but one of its options is refused."""

    def __init__(self, command: str, option: str) -> None:
        """Record the refused option.

        Args:
            command: The command name.
            option: The option as written, for example `-o` or `--output`.
        """
        super().__init__(f"{command} {option}", "this option is not allowed")


class GrantRefusedError(ValueError):
    """The operator asked to share or unshare a path that cannot be changed that way.

    Attributes:
        path: The path as requested.
        reason: Why the change was refused.
    """

    def __init__(self, path: Path | str, reason: str) -> None:
        """Record the refused change.

        Args:
            path: The path as requested.
            reason: A short explanation.
        """
        self.path = str(path)
        self.reason = reason
        super().__init__(f"cannot change access to {self.path}: {reason}")


class GrantOverriddenError(GrantRefusedError):
    """An environment variable sets the shared folders, so an edit to lychd.toml would not apply."""

    def __init__(self, path: Path | str, variable: str) -> None:
        """Record which variable takes precedence.

        Args:
            path: The path as requested.
            variable: The environment variable that overrides lychd.toml.
        """
        self.variable = variable
        super().__init__(path, f"{variable} is set in the environment and overrides lychd.toml")
