"""Request and response shapes for the Nexus Paths and Execution pages.

Each view has a `from_*` constructor that turns a sandbox or host object into what the page
shows, so the controller only routes requests. `GrantRequest` is the body for sharing a path.
"""

from dataclasses import dataclass
from typing import Literal, Self

from lychd.config.commands import COMMAND_CATALOG, CommandSpec, OperandAccess
from lychd.config.settings import ExecutionSettings, SandboxBackend
from lychd.domain.sandbox.schemas import AccessMode, AccessPolicy, AccessRoot, RootKind
from lychd.domain.sandbox.service import SYSTEM_PATH
from lychd.system.browse import EntryKind, FolderEntry, FolderListing


@dataclass(frozen=True, slots=True)
class RootView:
    """One shared folder or file on the Paths page."""

    path: str
    resolved: str
    source: str
    label: str
    exists: bool
    kind: RootKind
    removable: bool

    @classmethod
    def from_root(cls, root: AccessRoot) -> Self:
        """Describe a shared folder or file.

        Args:
            root: The entry from the access policy.

        Returns:
            The entry as the page shows it.
        """
        return cls(
            path=str(root.path),
            resolved=str(root.resolved),
            source=root.source,
            label=root.label,
            exists=root.exists,
            kind=root.kind,
            removable=root.removable,
        )


@dataclass(frozen=True, slots=True)
class PathsView:
    """Everything on the Paths page."""

    read_only: list[RootView]
    read_write: list[RootView]
    protected: list[str]
    write_protected: list[str]
    workspace: str

    @classmethod
    def from_policy(cls, policy: AccessPolicy) -> Self:
        """Describe the folders the agent may use.

        Args:
            policy: The access policy in effect.

        Returns:
            Read-only and read-write folders, closed folders, read-only settings and the workspace.
        """
        return cls(
            read_only=[RootView.from_root(root) for root in policy.read_only],
            read_write=[RootView.from_root(root) for root in policy.read_write],
            protected=[str(path) for path in policy.protected],
            write_protected=[str(path) for path in policy.write_protected],
            workspace=str(policy.workspace),
        )


@dataclass(frozen=True, slots=True)
class CommandView:
    """One catalog command on the Execution page."""

    name: str
    description: str
    access: OperandAccess
    writes_last_operand: bool
    enabled: bool

    @classmethod
    def from_spec(cls, spec: CommandSpec, *, enabled: bool) -> Self:
        """Describe a catalog command.

        Args:
            spec: The catalog entry.
            enabled: Whether `lychd.toml` switches it on.

        Returns:
            The command as the page shows it.
        """
        return cls(spec.name, spec.description, spec.operands, spec.last_operand_write, enabled)


@dataclass(frozen=True, slots=True)
class SandboxView:
    """The sandbox section of the Execution page."""

    backend: SandboxBackend
    enforcement: str
    executable_path: str


@dataclass(frozen=True, slots=True)
class ExecutionView:
    """Everything on the Execution page."""

    mode: Literal["native", "containerized"]
    sandbox: SandboxView
    timeout_seconds: int
    max_output_bytes: int
    commands: list[CommandView]

    @classmethod
    def from_settings(cls, execution: ExecutionSettings) -> Self:
        """Describe how the agent runs commands, listing the whole catalog.

        Args:
            execution: The execution settings in effect.

        Returns:
            Mode, sandbox, limits and every catalog command with whether it is switched on.
        """
        enabled = set(execution.allowed_commands)
        return cls(
            mode=execution.mode,
            sandbox=SandboxView(
                backend=execution.sandbox,
                enforcement="LychD checks every command and path before running it; no OS sandbox yet",
                executable_path=SYSTEM_PATH,
            ),
            timeout_seconds=execution.timeout_seconds,
            max_output_bytes=execution.max_output_bytes,
            commands=[CommandView.from_spec(spec, enabled=spec.name in enabled) for spec in COMMAND_CATALOG.values()],
        )


@dataclass(frozen=True, slots=True)
class GrantRequest:
    """Share a folder or file with the agent.

    Attributes:
        path: Absolute, or starting with `~`.
        mode: `ro` for read-only, `rw` for read-write.
    """

    path: str
    mode: AccessMode = "ro"


@dataclass(frozen=True, slots=True)
class GrantResult:
    """A grant that was saved to `lychd.toml`."""

    entry: str
    mode: AccessMode
    message: str


@dataclass(frozen=True, slots=True)
class MessageView:
    """Why a request could not be carried out."""

    message: str


@dataclass(frozen=True, slots=True)
class EntryView:
    """One item in the folder picker."""

    name: str
    path: str
    kind: EntryKind

    @classmethod
    def from_entry(cls, entry: FolderEntry) -> Self:
        """Describe a folder item.

        Args:
            entry: The item from the folder listing.

        Returns:
            The item as the picker shows it.
        """
        return cls(entry.name, str(entry.path), entry.kind)


@dataclass(frozen=True, slots=True)
class BrowseView:
    """One folder in the folder picker."""

    path: str
    parent: str | None
    entries: list[EntryView]
    truncated: bool

    @classmethod
    def from_listing(cls, listing: FolderListing) -> Self:
        """Describe a folder's contents.

        Args:
            listing: The folder listing.

        Returns:
            The folder, its parent and its items, folders first.
        """
        return cls(
            path=str(listing.path),
            parent=str(listing.parent) if listing.parent else None,
            entries=[EntryView.from_entry(entry) for entry in listing.entries],
            truncated=listing.truncated,
        )
