"""The single entry point to the sandbox: the `Sandbox` facade.

Agent tools and HTTP controllers use a `Sandbox` instead of calling the guards one by one. It
bundles the folder policy, the execution settings and the executor, and offers the three guarded
operations: `read_file`, `write_file` and `run` (the `exec_shell` guard). Build one per request
or per agent run with `Sandbox.from_settings`, so edits to `lychd.toml` take effect.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from shutil import which
from typing import Final, Self

from lychd.config.commands import CommandSpec
from lychd.config.settings import ExecutionSettings, Settings
from lychd.domain.sandbox import files
from lychd.domain.sandbox.arguments import check_command
from lychd.domain.sandbox.errors import CommandDeniedError
from lychd.domain.sandbox.executor import Executor, get_executor
from lychd.domain.sandbox.guard import check_access
from lychd.domain.sandbox.policy import build_policy
from lychd.domain.sandbox.schemas import AccessPolicy, CommandResult, FileText, Limits
from lychd.system.paths import SystemPaths

# Look up executables only in system folders, so a file in a shared folder cannot stand in for one.
SYSTEM_PATH: Final = "/usr/bin:/bin"


@dataclass(frozen=True, slots=True)
class Sandbox:
    """What the agent may read, write and run, and the operations that enforce it.

    Attributes:
        policy: The folders the agent may use.
        execution: Switched-on commands, time limit and output cap.
        executor: How checked commands are spawned.
    """

    policy: AccessPolicy
    execution: ExecutionSettings
    executor: Executor

    @classmethod
    def from_settings(cls, settings: Settings, paths: SystemPaths | None = None) -> Self:
        """Build a sandbox from loaded settings.

        Args:
            settings: Settings with the shared folders and the `[execution]` section.
            paths: LychD's folders for this user. Defaults to `get_paths()`.

        Returns:
            A sandbox using the executor named by `execution.sandbox`.
        """
        execution = settings.execution
        return cls(build_policy(settings, paths), execution, get_executor(execution.sandbox))

    @property
    def limits(self) -> Limits:
        """Return the bounds applied to every command.

        Returns:
            The configured time limit and output cap.
        """
        return Limits(self.execution.timeout_seconds, self.execution.max_output_bytes)

    def check_command(self, argv: Sequence[str], cwd: Path) -> CommandSpec:
        """Check a command line without running it.

        Args:
            argv: The command and its arguments.
            cwd: The resolved working folder.

        Returns:
            The catalog entry for the command.

        Raises:
            CommandDeniedError: The command or one of its options is not allowed.
            AccessDeniedError: A path argument is outside the allowed folders or read-only.
        """
        return check_command(self.policy, self.execution, argv, cwd)

    def run(self, argv: Sequence[str], cwd: Path | str | None = None) -> CommandResult:
        """Check and run one command for the agent.

        The command, every path argument and the working folder are checked first. The program
        is taken from `SYSTEM_PATH` and runs with only `PATH`, `HOME` and `LANG` set.

        Args:
            argv: The command and its arguments.
            cwd: The working folder. Relative paths are taken from the workspace, which is also the
                default and is created if missing.

        Returns:
            The command line, the folder it ran in, and what the process produced.

        Raises:
            CommandDeniedError: The command is not allowed or not installed.
            AccessDeniedError: The working folder or a path argument is not allowed.
            NotADirectoryError: The working folder does not exist.
        """
        if cwd is None:
            self.policy.workspace.mkdir(parents=True, exist_ok=True)
            cwd = self.policy.workspace
        workdir = check_access(self.policy, cwd, "read", self.policy.workspace)
        if not workdir.is_dir():
            raise NotADirectoryError(str(workdir))
        spec = self.check_command(argv, workdir)
        executable = which(spec.name, path=SYSTEM_PATH)
        if executable is None:
            raise CommandDeniedError(spec.name, f"not installed in {SYSTEM_PATH}")

        env = {"PATH": SYSTEM_PATH, "HOME": str(self.policy.workspace), "LANG": "C.UTF-8"}
        output = self.executor.run([executable, *argv[1:]], workdir, env, self.limits)
        return CommandResult(argv=tuple(argv), cwd=workdir, output=output)

    def read_file(self, path: Path | str, max_bytes: int | None = None, cwd: Path | None = None) -> FileText:
        """Read a text file inside a shared folder.

        Args:
            path: The file. Relative paths are taken from `cwd`.
            max_bytes: Read at most this many bytes. Defaults to the output cap.
            cwd: The folder for relative paths. Defaults to the workspace.

        Returns:
            The file's text, capped.

        Raises:
            AccessDeniedError: The file is outside the shared folders.
            IsADirectoryError: The path is a folder.
        """
        limit = max_bytes if max_bytes is not None else self.execution.max_output_bytes
        return files.read_file(self.policy, path, limit, cwd)

    def write_file(self, path: Path | str, content: str, cwd: Path | None = None) -> Path:
        """Create or replace a text file inside a read-write folder.

        Args:
            path: The file. Relative paths are taken from `cwd`.
            content: The text to write, encoded as UTF-8.
            cwd: The folder for relative paths. Defaults to the workspace.

        Returns:
            The resolved path that was written.

        Raises:
            AccessDeniedError: The file is outside the read-write folders.
        """
        return files.write_file(self.policy, path, content, cwd)
