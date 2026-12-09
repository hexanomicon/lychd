"""Check a path against the access policy before the agent touches it.

Every path is resolved first: `~` is expanded, relative paths are joined to the working folder,
`..` is collapsed and symlinks are followed. A symlink inside a shared folder that points outside
is therefore refused. These are app-level checks: a file swapped for a symlink between the check
and its use is not caught. An OS sandbox (nono with Landlock) will close that gap later.
"""

from pathlib import Path

from lychd.domain.sandbox.errors import AccessDeniedError
from lychd.domain.sandbox.schemas import Access, AccessPolicy


def resolve_path(raw: str | Path, cwd: Path, *, expand_user: bool = True) -> Path:
    """Resolve a path the way the operating system will open it.

    Args:
        raw: The path as given by the agent.
        cwd: The working folder for relative paths.
        expand_user: Expand a leading `~`. Turn this off for command arguments: no shell runs,
            so a program opens `~/x` as a folder named `~` under its working folder.

    Returns:
        The absolute path with `..` collapsed and symlinks followed.
    """
    path = Path(raw)
    if expand_user:
        path = path.expanduser()
    if not path.is_absolute():
        path = cwd / path
    return path.resolve(strict=False)


def check_access(
    policy: AccessPolicy,
    raw: str | Path,
    needed: Access,
    cwd: Path,
    *,
    expand_user: bool = True,
) -> Path:
    """Allow a read or write only inside the shared folders.

    When shared folders are nested, the innermost one decides whether a write is allowed: a
    read-only library inside a read-write folder stays read-only. If the same folder is shared
    both ways, read-write wins.

    Args:
        policy: The folders the agent may use.
        raw: The path as given by the agent.
        needed: `read` passes in any shared folder; `write` only where the innermost one is read-write.
        cwd: The working folder for relative paths.
        expand_user: Expand a leading `~`; see `resolve_path`.

    Returns:
        The resolved path that passed the check.

    Raises:
        AccessDeniedError: The path is protected, outside every shared folder, or read-only.
    """
    resolved = resolve_path(raw, cwd, expand_user=expand_user)
    if any(resolved.is_relative_to(closed) for closed in policy.protected):
        raise AccessDeniedError(raw, needed, "LychD keeps this folder closed to the agent")
    matches = [root for root in policy.roots if resolved.is_relative_to(root.resolved)]
    if not matches:
        raise AccessDeniedError(raw, needed, "outside the folders shared with the agent")
    if needed == "read":
        return resolved
    if any(resolved.is_relative_to(locked) for locked in policy.write_protected):
        raise AccessDeniedError(raw, needed, "LychD settings are read-only to the agent")
    depth = max(len(root.resolved.parts) for root in matches)
    if any(root.mode == "rw" and len(root.resolved.parts) == depth for root in matches):
        return resolved
    raise AccessDeniedError(raw, needed, "this folder is shared read-only")
