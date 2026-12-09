"""Request and response shapes for the development-only sandbox endpoints.

Every endpoint answers with a `TryResult`, including refusals and bad input, so the test page can
show any outcome the same way.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Self

from lychd.domain.sandbox.schemas import CommandResult, FileText

type Outcome = Literal["ran", "read", "wrote", "denied", "error"]


@dataclass(frozen=True, slots=True)
class RunRequest:
    """A command line to split like a shell would, and an optional working folder."""

    command: str
    cwd: str | None = None


@dataclass(frozen=True, slots=True)
class ReadRequest:
    """A file to read."""

    path: str


@dataclass(frozen=True, slots=True)
class WriteRequest:
    """A file to write, and its text."""

    path: str
    content: str


@dataclass(frozen=True, slots=True)
class TryResult:
    """What happened to one request from the test page."""

    outcome: Outcome
    message: str
    path: str | None = None
    exit_code: int | None = None
    stdout: str = ""
    stderr: str = ""
    truncated: bool = False
    timed_out: bool = False

    @classmethod
    def from_command(cls, result: CommandResult) -> Self:
        """Describe a finished command.

        Args:
            result: The command and what it produced.

        Returns:
            Outcome `ran` with the exit status and output.
        """
        output = result.output
        return cls(
            outcome="ran",
            message="stopped at the time limit" if output.timed_out else f"exit {output.exit_code}",
            path=str(result.cwd),
            exit_code=output.exit_code,
            stdout=output.stdout,
            stderr=output.stderr,
            truncated=output.truncated,
            timed_out=output.timed_out,
        )

    @classmethod
    def from_file(cls, text: FileText) -> Self:
        """Describe a file that was read.

        Args:
            text: The file and its capped text.

        Returns:
            Outcome `read` with the text as `stdout`.
        """
        return cls("read", "read", path=str(text.path), stdout=text.text, truncated=text.truncated)

    @classmethod
    def from_written(cls, path: Path) -> Self:
        """Describe a file that was written.

        Args:
            path: The resolved path that was written.

        Returns:
            Outcome `wrote` with the path.
        """
        return cls("wrote", "written", path=str(path))
