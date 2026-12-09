"""Work out which folders the agent may read and write: `build_policy`.

The agent always gets LychD's own folders: Crypt (the data folder) read-write, and Codex
(configuration), the cache and the models folder read-only. The operator adds more in
`lychd.toml`: `library_sources` read-only and `work_sources` read-write. Crypt subfolders that hold
the database and installed extensions stay closed even though Crypt itself is writable.
"""

from pathlib import Path
from typing import Final

from lychd.config.constants import CONFIG_FILENAME, RUNES_DIRNAME
from lychd.config.settings import Settings
from lychd.domain.sandbox.schemas import AccessMode, AccessPolicy, AccessRoot, RootSource
from lychd.system.paths import SystemPaths, get_paths

# Crypt subfolders the agent can neither read nor write.
PROTECTED_CRYPT_DIRS: Final[tuple[str, ...]] = ("postgres", "extensions")
# The agent's default working folder inside Crypt.
WORKSPACE_DIRNAME: Final = "lab"


def _root(path: Path, mode: AccessMode, source: RootSource) -> AccessRoot:
    """Describe one shared folder, resolving symlinks once.

    Args:
        path: The folder as configured.
        mode: `ro` or `rw`.
        source: Where the folder comes from.

    Returns:
        The shared folder with its resolved location.
    """
    return AccessRoot(path=path, resolved=path.expanduser().resolve(), mode=mode, source=source)


def build_policy(settings: Settings, paths: SystemPaths | None = None) -> AccessPolicy:
    """Build the access policy from settings and LychD's folders.

    Args:
        settings: Loaded settings with the operator's shared folders.
        paths: LychD's folders for this user. Defaults to `get_paths()`.

    Returns:
        The policy every file and command check uses.
    """
    paths = paths or get_paths()
    lychd = settings.lychd
    roots = (
        _root(paths.data, "rw", "crypt"),
        *(_root(path, "rw", "work_sources") for path in lychd.work_sources),
        _root(paths.config, "ro", "codex"),
        _root(paths.cache, "ro", "cache"),
        _root(lychd.models_dir, "ro", "models"),
        *(_root(path, "ro", "library_sources") for path in lychd.library_sources),
    )
    crypt, codex = roots[0].resolved, paths.config.resolve()
    return AccessPolicy(
        roots=roots,
        protected=tuple(crypt / name for name in PROTECTED_CRYPT_DIRS),
        write_protected=(codex / CONFIG_FILENAME, codex / RUNES_DIRNAME),
        workspace=crypt / WORKSPACE_DIRNAME,
    )
