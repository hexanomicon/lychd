"""Let the operator share or unshare a folder or file: `grant` and `revoke`.

A grant is written to `lychd.toml` (`library_sources` for read-only, `work_sources` for
read-write) and takes effect on the next request, when the sandbox is rebuilt from settings. The
agent cannot reach these functions: its tools make no HTTP calls and cannot write `lychd.toml`.

A grant is refused when it could not work or would defeat the sandbox: the path is missing or
relative, it is the whole disk, it sits in a folder LychD keeps closed, it would make LychD's
settings writable, or an environment variable overrides the lists so the edit would not apply.
"""

import os
from pathlib import Path
from typing import Final

from lychd.config.settings_file import SourceKey, add_entry, remove_entry
from lychd.domain.sandbox.errors import GrantOverriddenError, GrantRefusedError
from lychd.domain.sandbox.schemas import AccessMode, AccessPolicy

KEY_FOR_MODE: Final[dict[AccessMode, SourceKey]] = {"ro": "library_sources", "rw": "work_sources"}
# Settings read the environment before lychd.toml; these names set the lists there.
_ENVIRONMENT_KEYS: Final[tuple[str, ...]] = ("LYCHD__LIBRARY_SOURCES", "LYCHD__WORK_SOURCES")


def _check_not_overridden(raw: str) -> None:
    """Refuse an edit that an environment variable would hide.

    Args:
        raw: The path as requested, for the error message.

    Raises:
        GrantOverriddenError: A variable that sets the shared folders is present.
    """
    present = {name.upper() for name in os.environ}
    for variable in _ENVIRONMENT_KEYS:
        if variable in present:
            raise GrantOverriddenError(raw, variable)


def _absolute(raw: str) -> Path:
    """Resolve a requested path, which must be absolute or start with `~`.

    Args:
        raw: The path as requested.

    Returns:
        The resolved path; it may not exist.

    Raises:
        GrantRefusedError: The path is empty or relative.
    """
    path = Path(raw.strip()).expanduser()
    if not raw.strip() or not path.is_absolute():
        raise GrantRefusedError(raw, "use an absolute path or one starting with ~")
    return path.resolve()


def grant(config_file: Path, policy: AccessPolicy, raw: str, mode: AccessMode) -> str:
    """Share a folder or file with the agent, read-only or read-write.

    Granting a path that is already shared with the other mode switches its mode.

    Args:
        config_file: The settings file to edit.
        policy: The policy in effect, for the folders LychD keeps closed.
        raw: The path as requested, absolute or starting with `~`.
        mode: `ro` for read-only, `rw` for read-write.

    Returns:
        The entry as stored in `lychd.toml`.

    Raises:
        GrantRefusedError: The path cannot be shared; see the module docstring.
        GrantOverriddenError: An environment variable overrides the shared-folder lists.
        SettingsFileError: `lychd.toml` is not valid TOML, or the lists have the wrong shape.
    """
    _check_not_overridden(raw)
    path = _absolute(raw)
    if not path.exists():
        raise GrantRefusedError(raw, "nothing exists at this path")
    if path == Path(path.anchor):
        raise GrantRefusedError(raw, "sharing the whole disk would switch the sandbox off")
    if any(path.is_relative_to(closed) for closed in policy.protected):
        raise GrantRefusedError(raw, "LychD keeps this folder closed to the agent")
    if mode == "rw" and any(path.is_relative_to(locked) for locked in policy.write_protected):
        raise GrantRefusedError(raw, "LychD settings stay read-only to the agent")
    return add_entry(config_file, KEY_FOR_MODE[mode], path)


def revoke(config_file: Path, raw: str) -> bool:
    """Stop sharing a folder or file that the operator added.

    LychD's own folders are not in the lists, so they cannot be revoked. A path that no longer
    exists can still be revoked.

    Args:
        config_file: The settings file to edit.
        raw: The path as requested, absolute or starting with `~`.

    Returns:
        True if an entry was removed; False if the operator had not added this path.

    Raises:
        GrantRefusedError: The path is empty or relative.
        GrantOverriddenError: An environment variable overrides the shared-folder lists.
        SettingsFileError: `lychd.toml` is not valid TOML, or the lists have the wrong shape.
    """
    _check_not_overridden(raw)
    return remove_entry(config_file, _absolute(raw))
