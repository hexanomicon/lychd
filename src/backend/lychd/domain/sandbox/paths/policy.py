"""Define the approved paths and freeze their locations for one profile revision."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

type AccessMode = Literal["ro", "rw"]


def _approved_path(path: Path) -> Path:
    """Resolve an operator-approved path without depending on the process working directory.

    Args:
        path (Path): Absolute path or a path beginning with an expandable home directory.

    Returns:
        Path: Canonical path at activation of this profile revision.

    Raises:
        ValueError: The approved path is relative.
    """
    expanded = path.expanduser()
    if not expanded.is_absolute():
        msg = "Approved paths must be absolute"
        raise ValueError(msg)
    return expanded.resolve()


@dataclass(frozen=True, slots=True)
class AccessRoot:
    """One approved path and its access. Only an existing directory grants descendants."""

    path: Path
    access: AccessMode
    is_directory: bool = field(init=False)

    def __post_init__(self) -> None:
        """Validate the access mode and snapshot the location of the approved root.

        Raises:
            ValueError: The access mode is invalid or the root is relative.
        """
        if self.access not in ("ro", "rw"):
            msg = "Root access must be read-only or read-write"
            raise ValueError(msg)
        canonical = _approved_path(self.path)
        object.__setattr__(self, "path", canonical)
        object.__setattr__(self, "is_directory", canonical.is_dir())


@dataclass(frozen=True, slots=True)
class AccessPolicy:
    """Approved roots, explicit denials, and a working directory for one profile.

    The workspace supplies the base for relative paths. Its presence does not grant access.
    """

    roots: tuple[AccessRoot, ...] = ()
    workspace: Path | None = None
    protected: tuple[Path, ...] = ()
    write_protected: tuple[Path, ...] = ()

    def __post_init__(self) -> None:
        """Snapshot the workspace and protected paths at profile activation.

        Raises:
            ValueError: A workspace or protected path is relative.
        """
        object.__setattr__(self, "roots", tuple(self.roots))
        if self.workspace is not None:
            object.__setattr__(self, "workspace", _approved_path(self.workspace))
        object.__setattr__(self, "protected", tuple(_approved_path(path) for path in self.protected))
        object.__setattr__(self, "write_protected", tuple(_approved_path(path) for path in self.write_protected))
