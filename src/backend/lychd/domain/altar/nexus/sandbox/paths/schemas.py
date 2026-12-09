"""Describe configured source roots in the Nexus Paths response."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class PathsView:
    """Configured source paths, grouped by the requested access mode."""

    read_only: tuple[str, ...]
    read_write: tuple[str, ...]
