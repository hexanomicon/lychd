"""Create the missing layout folders and starter files for one user.

`install_layout` is the entry point. A rerun inspects the disk again and completes what is missing.
"""

import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from lychd.system.constants import PATH_POSTGRES_DATA_DIR
from lychd.system.layout.admin import AdminStep
from lychd.system.layout.filesystems.base import Filesystem
from lychd.system.layout.schemas import LayoutEntry, PathState, UninstallScope
from lychd.system.layout.service import LayoutService
from lychd.system.paths import SystemRoots


class InstallOutcome(StrEnum):
    """What install did to one path."""

    CREATED = "created"
    PRESENT = "already present"
    NEEDS_ADMIN = "needs administrator"
    BLOCKED = "blocked"


@dataclass(frozen=True, slots=True)
class InstallResult:
    """The outcome for one folder or starter file.

    Attributes:
        root (Path): Absolute path of the user directory that holds the path.
        relative (Path): Location under the root.
        outcome (InstallOutcome): What install did.
        reason (str | None): Why the path is blocked or needs an administrator.
    """

    root: Path
    relative: Path
    outcome: InstallOutcome
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class InstallReport:
    """Everything one install run did.

    Attributes:
        results (tuple[InstallResult, ...]): One result per folder, then one per starter file.
        steps (tuple[AdminStep, ...]): Commands left for an administrator.
        hint (str | None): Why database snapshots are unavailable, or None when they are available.
    """

    results: tuple[InstallResult, ...]
    steps: tuple[AdminStep, ...]
    hint: str | None

    @property
    def complete(self) -> bool:
        """Check that nothing is blocked or left for an administrator.

        Returns:
            bool: Whether every path is in place.
        """
        return all(result.outcome in {InstallOutcome.CREATED, InstallOutcome.PRESENT} for result in self.results)


def install_layout(
    filesystem: Filesystem, roots: SystemRoots, seed: Callable[[Path], Mapping[Path, bool]]
) -> InstallReport:
    """Create every missing folder, then the starter files. Existing paths keep their contents and mode.

    A failure affects only its own path. Finished work stays in place.

    Args:
        filesystem (Filesystem): Adapter that does all disk access.
        roots (SystemRoots): Directories returned by `get_paths()`.
        seed (Callable[[Path], Mapping[Path, bool]]): Writes missing starter files under the config root and
            returns True for each file it created. Skipped unless every config folder is in place.

    Returns:
        InstallReport: Results, administrator steps and the snapshot hint.
    """
    results: list[InstallResult] = []
    steps: list[AdminStep] = []
    fallback: str | None = None
    config_ready = True
    for entry in LayoutService(filesystem, roots).status().entries:
        # Inspected again because creating an earlier folder may have changed the answer.
        inspection = filesystem.inspect_path(entry.root, entry.spec.relative)
        outcome, reason = InstallOutcome.PRESENT, inspection.reason
        if inspection.state is PathState.BLOCKED:
            outcome = InstallOutcome.BLOCKED
        elif inspection.state is PathState.MISSING:
            try:
                note = filesystem.create(entry.root / entry.spec.relative, entry.spec.storage)
            except OSError as error:
                outcome, reason, step = _failure(entry, error)
                steps += [step] if step else []
            else:
                outcome = InstallOutcome.CREATED
                fallback = note or fallback
        if entry.spec.scope is UninstallScope.CONFIG:
            config_ready &= outcome in {InstallOutcome.CREATED, InstallOutcome.PRESENT}
        results.append(InstallResult(entry.root, entry.spec.relative, outcome, reason))

    if config_ready:
        try:
            seeded = seed(roots.config)
        except OSError as error:
            path = Path(error.filename or roots.config)
            relative = path.relative_to(roots.config) if path.is_relative_to(roots.config) else path
            results.append(InstallResult(roots.config, relative, InstallOutcome.BLOCKED, error.strerror or str(error)))
        else:
            results += [
                InstallResult(
                    roots.config,
                    path.relative_to(roots.config),
                    InstallOutcome.CREATED if created else InstallOutcome.PRESENT,
                )
                for path, created in seeded.items()
            ]
    return InstallReport(tuple(results), tuple(dict.fromkeys(steps)), fallback or _snapshot_hint(filesystem, roots))


def _failure(entry: LayoutEntry, error: OSError) -> tuple[InstallOutcome, str, AdminStep | None]:
    """Decide whether an administrator can fix a folder that could not be created.

    Args:
        entry (LayoutEntry): The folder.
        error (OSError): Failure, whose file name is the first folder that could not be created.

    Returns:
        tuple[InstallOutcome, str, AdminStep | None]: Outcome, reason and the step that unblocks a rerun.
    """
    path = Path(error.filename or entry.root / entry.spec.relative)
    reason = f"{path}: {error.strerror or error}"
    if not isinstance(error, PermissionError) or os.name != "posix":
        return InstallOutcome.BLOCKED, reason, None
    parent = path.parent
    if parent.stat().st_uid == os.getuid():
        return InstallOutcome.BLOCKED, f"{parent} is read-only. Make it writable with chmod u+rwx", None
    # Only the first missing folder needs an administrator. The rerun creates the rest as the user.
    command = ("install", "-d", "-m", "0700", "-o", str(os.getuid()), "-g", str(os.getgid()), "--", str(path))
    step = AdminStep(f"{parent} belongs to another user, so LychD cannot create {path.name} in it.", command)
    return InstallOutcome.NEEDS_ADMIN, f"{parent} belongs to another user", step


def _snapshot_hint(filesystem: Filesystem, roots: SystemRoots) -> str | None:
    """Explain why database snapshots are unavailable.

    Args:
        filesystem (Filesystem): Adapter that reads filesystem types.
        roots (SystemRoots): Directories returned by `get_paths()`.

    Returns:
        str | None: One or two sentences, or None when snapshots are available or the filesystem is unknown.
    """
    database = roots.data / PATH_POSTGRES_DATA_DIR
    kind = filesystem.filesystem_type(database)
    if kind is None or filesystem.supports_snapshots(database):
        return None
    if kind == "btrfs":
        return f"{database} is a regular directory, so PostgreSQL snapshots are unavailable. It was left as it is."
    return f"{database} is on {kind}. Btrfs is recommended, because PostgreSQL snapshots need it."
