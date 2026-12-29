"""Describe the Nexus Paths requests and responses with the field names that Altar uses."""

from datetime import datetime
from typing import Literal

from msgspec import UNSET, Struct, UnsetType

type PathAccess = Literal["read-only", "read-write", "closed"]


class PathEntry(Struct, frozen=True, kw_only=True, rename="camel"):
    """One path that Vessel may open or that LychD keeps closed. A directory ends with a separator."""

    name: str
    path: str
    resolved_path: str
    owner: Literal["operator", "lychd"]
    access: PathAccess
    status: Literal["active", "missing", "built-in"]
    mounted_in: tuple[str, ...]
    used_by: tuple[str, ...]
    setting: str
    loaded_at: datetime
    fixed_reason: str | UnsetType = UNSET
    write_protected: bool | UnsetType = UNSET
    warning: str | UnsetType = UNSET


class EnforcementLayer(Struct, frozen=True, rename="camel"):
    """One layer that limits file access."""

    name: str
    state: Literal["active", "unverified", "not-configured", "not-used"]


class Enforcement(Struct, frozen=True, rename="camel"):
    """What Vessel knows about the layers that enforce the list."""

    state: Literal["verified", "unverified", "unavailable"]
    layers: tuple[EnforcementLayer, ...]
    checked_at: datetime


class ShareRequest(Struct, frozen=True, forbid_unknown_fields=True):
    """A path to share, or a shared path that changes its access."""

    path: str
    access: Literal["read-only", "read-write"]


class PathsSnapshot(Struct, frozen=True, rename="camel"):
    """Every path rule in force, and the home directory behind ~."""

    home: str
    entries: tuple[PathEntry, ...]
    enforcement: Enforcement
