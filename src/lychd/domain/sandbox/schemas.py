"""Data shapes shared by the sandbox guards: folders, limits and results.

Only data lives here: no checks and no I/O beyond the `exists` property. `AccessPolicy` is what the
guards check against, `Limits` bounds a command, and `CommandResult` / `FileText` are what the
guards return.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Final, Literal

type Access = Literal["read", "write"]
type AccessMode = Literal["ro", "rw"]
type RootKind = Literal["folder", "file", "missing"]
type RootSource = Literal["crypt", "work_sources", "codex", "cache", "models", "library_sources"]

ROOT_LABELS: Final[dict[RootSource, str]] = {
    "crypt": "LychD workspace (Crypt)",
    "work_sources": "Added in lychd.toml (work_sources)",
    "codex": "LychD configuration (Codex)",
    "cache": "LychD cache",
    "models": "Models folder",
    "library_sources": "Added in lychd.toml (library_sources)",
}


@dataclass(frozen=True, slots=True)
class AccessRoot:
    """One folder, or a single file, shared with the agent.

    Attributes:
        path: The folder or file as configured.
        resolved: The real location, with symlinks followed, used for every check.
        mode: `ro` for read-only, `rw` for read-write.
        source: Where the folder comes from.
    """

    path: Path
    resolved: Path
    mode: AccessMode
    source: RootSource

    @property
    def label(self) -> str:
        """Describe the source for people.

        Returns:
            A short label such as "Models folder".
        """
        return ROOT_LABELS[self.source]

    @property
    def exists(self) -> bool:
        """Check whether the shared folder or file exists right now.

        Returns:
            True if the resolved path exists.
        """
        return self.resolved.exists()

    @property
    def kind(self) -> RootKind:
        """Tell a shared folder from a single shared file.

        Returns:
            `folder`, `file`, or `missing` if nothing is there right now.
        """
        if self.resolved.is_dir():
            return "folder"
        return "file" if self.resolved.exists() else "missing"

    @property
    def removable(self) -> bool:
        """Check whether the operator added this entry and can remove it.

        Returns:
            True for `library_sources` and `work_sources`; LychD's own folders stay.
        """
        return self.source in {"library_sources", "work_sources"}


@dataclass(frozen=True, slots=True)
class AccessPolicy:
    """Every folder the agent may use, and the folders closed to it.

    Attributes:
        roots: Shared folders, read-write ones first.
        protected: Resolved folders the agent can neither read nor write.
        write_protected: Resolved paths the agent may read but never write: LychD's settings file
            and Runes. On macOS, Codex and Crypt are the same folder, so without this the agent
            could edit `lychd.toml` and widen its own access.
        workspace: The default working folder for commands and relative file paths.
    """

    roots: tuple[AccessRoot, ...]
    protected: tuple[Path, ...]
    write_protected: tuple[Path, ...]
    workspace: Path

    @property
    def read_only(self) -> tuple[AccessRoot, ...]:
        """List the read-only folders.

        Returns:
            Folders with mode `ro`.
        """
        return tuple(root for root in self.roots if root.mode == "ro")

    @property
    def read_write(self) -> tuple[AccessRoot, ...]:
        """List the read-write folders.

        Returns:
            Folders with mode `rw`.
        """
        return tuple(root for root in self.roots if root.mode == "rw")


@dataclass(frozen=True, slots=True)
class Limits:
    """Bounds on one command.

    Attributes:
        timeout_seconds: Stop the command after this long.
        max_output_bytes: Keep at most this many bytes of each output stream.
    """

    timeout_seconds: int
    max_output_bytes: int


@dataclass(frozen=True, slots=True)
class ProcessOutput:
    """What a spawned process produced, before it is tied to the agent's request.

    Attributes:
        exit_code: The exit status, or None if it was stopped at the time limit.
        stdout: Standard output, decoded as UTF-8 and capped.
        stderr: Standard error, decoded as UTF-8 and capped.
        truncated: True if either output was cut at the cap.
        timed_out: True if the process was stopped at the time limit.
        duration_seconds: Wall-clock run time.
    """

    exit_code: int | None
    stdout: str
    stderr: str
    truncated: bool
    timed_out: bool
    duration_seconds: float


@dataclass(frozen=True, slots=True)
class CommandResult:
    """A finished command, as returned to the agent.

    Attributes:
        argv: The command line as the agent gave it.
        cwd: The folder it ran in.
        output: What the process produced.
    """

    argv: tuple[str, ...]
    cwd: Path
    output: ProcessOutput


@dataclass(frozen=True, slots=True)
class FileText:
    """Text read from a file.

    Attributes:
        path: The resolved file path.
        text: The content, decoded as UTF-8 and capped.
        truncated: True if the file is longer than the cap.
    """

    path: Path
    text: str
    truncated: bool
