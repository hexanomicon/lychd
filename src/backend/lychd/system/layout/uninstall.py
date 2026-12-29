"""Decide what uninstall removes, check that it is safe, and remove it.

`plan_uninstall` only reads. It must report no problems and no administrator steps before
`remove_targets` runs. The caller stops and unregisters the services in between.
"""

import os
import shlex
import shutil
import stat
from collections.abc import Collection, Iterator
from dataclasses import dataclass, replace
from pathlib import Path

from lychd.system.constants import PATH_LYCHD_TOML, PATH_POLICY_TOML, PATH_POSTGRES_DIR, PATH_REACTOR_DIR
from lychd.system.layout.admin import AdminStep
from lychd.system.layout.filesystems.base import Filesystem
from lychd.system.layout.schemas import PathState, Storage, UninstallScope
from lychd.system.layout.service import LAYOUT
from lychd.system.paths import SystemRoots


@dataclass(frozen=True, slots=True)
class Target:
    """One managed file or folder on disk, removed with everything in it.

    Attributes:
        root (Path): Absolute path of the user directory that holds the target.
        path (Path): Absolute path of the target.
        scope (UninstallScope): Group the target belongs to.
        storage (Storage): Expected storage.
        files (int): Number of files in the target, including symlinks.
        size (int): Estimated bytes on disk.
    """

    root: Path
    path: Path
    scope: UninstallScope
    storage: Storage
    files: int = 0
    size: int = 0


@dataclass(frozen=True, slots=True)
class UninstallPlan:
    """What uninstall would do.

    Attributes:
        targets (tuple[Target, ...]): Files and folders to remove.
        kept (tuple[Path, ...]): Managed files and folders that stay.
        problems (tuple[str, ...]): Reasons that removal would be unsafe or would fail.
        steps (tuple[AdminStep, ...]): Commands an administrator must run first.
    """

    targets: tuple[Target, ...]
    kept: tuple[Path, ...]
    problems: tuple[str, ...]
    steps: tuple[AdminStep, ...]


@dataclass(frozen=True, slots=True)
class RemovalReport:
    """What uninstall did.

    Attributes:
        removed (tuple[Path, ...]): Paths that are gone.
        problems (tuple[str, ...]): Paths that could not be removed, with the reason.
        steps (tuple[AdminStep, ...]): Commands left for an administrator.
    """

    removed: tuple[Path, ...]
    problems: tuple[str, ...]
    steps: tuple[AdminStep, ...]


def plan_uninstall(filesystem: Filesystem, roots: SystemRoots, keep: Collection[UninstallScope]) -> UninstallPlan:
    """Measure every managed path and check that it can be removed safely, without changing the disk.

    Args:
        filesystem (Filesystem): Adapter that reads mounts and subvolumes.
        roots (SystemRoots): Directories returned by `get_paths()`.
        keep (Collection[UninstallScope]): Groups that stay.

    Returns:
        UninstallPlan: Targets, kept paths, problems and administrator steps.
    """
    targets: list[Target] = []
    kept: list[Path] = []
    problems: list[str] = []
    steps: list[AdminStep] = []
    for candidate in _managed(roots, keep_config=UninstallScope.CONFIG in keep):
        if candidate.scope in keep:
            kept += [candidate.path] if os.path.lexists(candidate.path) else []
        elif measured := _check(filesystem, roots, candidate, problems, steps):
            targets.append(measured)
    return UninstallPlan(tuple(targets), tuple(kept), tuple(problems), tuple(dict.fromkeys(steps)))


def remove_targets(filesystem: Filesystem, roots: SystemRoots, targets: Collection[Target]) -> RemovalReport:
    """Remove the planned targets, then the shared folders that are left empty.

    Each target is checked again right before its removal, because the disk may have changed since the
    plan. A failure affects only its own target.

    Args:
        filesystem (Filesystem): Adapter that reads mounts and subvolumes.
        roots (SystemRoots): Directories returned by `get_paths()`.
        targets (Collection[Target]): Targets of a plan without problems or administrator steps.

    Returns:
        RemovalReport: Removed paths, problems and administrator steps.
    """
    removed: list[Path] = []
    problems: list[str] = []
    steps: list[AdminStep] = []
    for target in targets:
        before = len(problems) + len(steps)
        if not _check(filesystem, roots, target, problems, steps) or len(problems) + len(steps) > before:
            continue
        if error := _delete(target.path):
            _record_failure(target.path, error, problems, steps)
        else:
            removed.append(target.path)

    # Several groups share these folders, and operators may keep their own files in them.
    for folder in dict.fromkeys((roots.data / PATH_REACTOR_DIR, roots.data / PATH_POSTGRES_DIR, *roots)):
        try:
            if folder.is_symlink() or not folder.is_dir() or any(folder.iterdir()):
                continue
            if folder.resolve() in filesystem.mount_points():
                continue
            folder.rmdir()
        except OSError as error:
            _record_failure(folder, error, problems, steps)
        else:
            removed.append(folder)
    return RemovalReport(tuple(removed), tuple(dict.fromkeys(problems)), tuple(dict.fromkeys(steps)))


def _managed(roots: SystemRoots, *, keep_config: bool) -> Iterator[Target]:
    """List every managed path that uninstall handles as one unit.

    Args:
        roots (SystemRoots): Directories returned by `get_paths()`.
        keep_config (bool): Whether to keep the approvals in `reactor/` together with the Codex.

    Yields:
        Target: Unmeasured target, which may be missing.
    """
    yield Target(roots.config, roots.config / PATH_LYCHD_TOML, UninstallScope.CONFIG, Storage.DIRECTORY)
    policy = roots.data / PATH_POLICY_TOML
    previous: Path | None = None
    for spec in LAYOUT:
        root = spec.root.locate(roots)
        path = root / spec.relative
        if previous and path.is_relative_to(previous):
            continue  # Removed together with its parent, such as runes/animators/ with runes/.
        previous = path
        if keep_config and path == policy.parent and os.path.lexists(policy) and not path.is_symlink():
            for child in sorted(path.iterdir()):
                scope = UninstallScope.CONFIG if child == policy else spec.scope
                yield Target(root, child, scope, Storage.DIRECTORY)
        else:
            yield Target(root, path, spec.scope, spec.storage)


def _check(
    filesystem: Filesystem, roots: SystemRoots, target: Target, problems: list[str], steps: list[AdminStep]
) -> Target | None:
    """Measure a target and look for anything that makes its removal unsafe or impossible.

    Args:
        filesystem (Filesystem): Adapter that reads mounts and subvolumes.
        roots (SystemRoots): Directories returned by `get_paths()`.
        target (Target): Target to check.
        problems (list[str]): Receives each reason not to remove the target.
        steps (list[AdminStep]): Receives each command that an administrator must run first.

    Returns:
        Target | None: The target with its file count and size, or None if it is missing or its path is blocked.
    """
    path = target.path
    parent = filesystem.inspect_path(target.root, path.relative_to(target.root).parent)
    if parent.state is PathState.BLOCKED:
        problems.append(f"{path}: {parent.reason}")
    if parent.state is not PathState.PRESENT or not os.path.lexists(path):
        return None
    # lychd.toml may be a link, for example to a dotfiles repository. Only the link is removed.
    is_folder = path.is_dir() and not path.is_symlink()
    if not is_folder and any(path == spec.root.locate(roots) / spec.relative for spec in LAYOUT):
        problems.append(f"{path} is not a directory.")
        return None

    resolved = path.resolve()
    for spec in LAYOUT:
        other = spec.root.locate(roots) / spec.relative
        if spec.scope is not target.scope and is_folder and other.resolve().is_relative_to(resolved):
            problems.append(f"{path} also contains {other}, which uninstall handles separately.")
            return None
    try:
        # A mount point elsewhere may lead to files that do not belong to LychD.
        mounts = [mount for mount in filesystem.mount_points() if mount.is_relative_to(resolved)]
    except OSError as error:
        problems.append(f"The mounts under {path} cannot be read: {error.strerror or error}")
        return None
    if mounts:
        problems.append(f"{path} contains a mount: {', '.join(map(str, mounts))}. Unmount it first.")
        return None
    if path != target.root:
        _check_access(path.parent, path.parent, problems, steps, recursive=False)
    return _measure(filesystem, target, problems, steps)


def _measure(filesystem: Filesystem, target: Target, problems: list[str], steps: list[AdminStep]) -> Target:
    """Count the files in a target and check every folder in it. Symlinks are counted, never followed.

    Args:
        filesystem (Filesystem): Adapter that recognizes subvolumes.
        target (Target): Existing target.
        problems (list[str]): Receives each reason not to remove the target.
        steps (list[AdminStep]): Receives each command that an administrator must run first.

    Returns:
        Target: The target with its file count and size.
    """
    files = size = 0
    pending = [target.path]
    while pending:
        path = pending.pop()
        try:
            size += path.lstat().st_blocks * 512
            if path.is_symlink() or not path.is_dir():
                files += 1
                continue
            expected = (path == target.path and target.storage is Storage.SUBVOLUME) or (
                path.parent == target.path and target.scope is UninstallScope.SNAPSHOTS
            )
            if filesystem.is_subvolume(path) and not expected:
                problems.append(f"{path} is an unexpected Btrfs subvolume. Move it away or delete it first.")
                continue
            if expected and filesystem.is_subvolume(path) and _is_read_only(path):
                command = shlex.join(("btrfs", "property", "set", str(path), "ro", "false"))
                problems.append(f"{path} is a read-only Btrfs snapshot. Make it writable first: {command}")
                continue
            if _check_access(path, target.path, problems, steps, recursive=True):
                pending += path.iterdir()
        except FileNotFoundError:
            continue  # Removed by another program in the meantime.
        except OSError as error:
            problems.append(f"{path}: {error.strerror or error}")
    return replace(target, files=files, size=size)


def _is_read_only(folder: Path) -> bool:
    """Check for a folder that nobody can change, whatever its permissions say.

    Args:
        folder (Path): Existing folder.

    Returns:
        bool: Whether the folder belongs to the user and allows writing, but the filesystem refuses it.
    """
    status = folder.stat()
    return status.st_uid == os.getuid() and bool(status.st_mode & stat.S_IWUSR) and not os.access(folder, os.W_OK)


def _check_access(folder: Path, owned: Path, problems: list[str], steps: list[AdminStep], *, recursive: bool) -> bool:
    """Check that the current user can list a folder and remove what is in it.

    Args:
        folder (Path): Existing folder.
        owned (Path): Managed path to hand over to the user if an administrator is needed.
        problems (list[str]): Receives the reason if the user can fix the permissions.
        steps (list[AdminStep]): Receives the command if only an administrator can.
        recursive (bool): Whether the administrator hands over everything in the managed path too.

    Returns:
        bool: Whether the folder is usable.
    """
    if os.access(folder, os.R_OK | os.W_OK | os.X_OK):
        return True
    if folder.stat().st_uid == os.getuid():
        problems.append(f"{folder} is read-only. Make it writable with chmod u+rwx first.")
        return False
    # Changing the owner deletes nothing. The rerun repeats every check and removes the files as the user.
    flags = ("-R", "-h") if recursive else ("-h",)
    command = ("chown", *flags, f"{os.getuid()}:{os.getgid()}", "--", str(owned))
    steps.append(AdminStep(f"{owned} holds files of another user, so LychD cannot remove them.", command))
    return False


def _delete(path: Path) -> OSError | None:
    """Remove a file, a symlink, or a folder with its contents, continuing past failures.

    Args:
        path (Path): Checked path.

    Returns:
        OSError | None: The first failure, or None when the path is gone.
    """
    errors: list[OSError] = []

    def record(_function: object, _path: str, error: BaseException) -> None:
        """Remember a failure so that rmtree removes the remaining files.

        Args:
            _function (object): Ignored.
            _path (str): Ignored, because the error names its path.
            error (BaseException): Failure reported by rmtree.
        """
        if isinstance(error, OSError):
            errors.append(error)

    try:
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path, onexc=record)
        else:
            path.unlink()
    except OSError as error:
        errors.append(error)
    return errors[0] if errors else None


def _record_failure(path: Path, error: OSError, problems: list[str], steps: list[AdminStep]) -> None:
    """Sort a failed removal into an administrator step or a problem.

    Args:
        path (Path): Target or shared folder that remains.
        error (OSError): Why it remains.
        problems (list[str]): Receives the failure unless an administrator can finish the removal.
        steps (list[AdminStep]): Receives the command that removes a folder which is already empty.
    """
    try:
        emptied = isinstance(error, PermissionError) and path.is_dir() and not any(path.iterdir())
    except OSError:
        emptied = False
    if emptied:
        reason = f"{path} is empty, but {path.parent} belongs to another user."
        steps.append(AdminStep(reason, ("rmdir", "--", str(path))))
    else:
        problems.append(f"{error.filename or path}: {error.strerror or error}")
