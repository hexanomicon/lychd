"""Define the read-only `lychd status` command."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import click

if TYPE_CHECKING:
    from pathlib import Path

    from lychd.cli.output import Status


@click.command()
def status() -> None:
    """Show which installation folders are present, missing or blocked.

    Raises:
        SystemExit: Exit code 1 when a folder is blocked.
    """
    from lychd.cli.output import Status, echo_tree
    from lychd.system.layout import LAYOUT, LayoutService, PathState
    from lychd.system.layout.filesystems import default_filesystem
    from lychd.system.paths import get_paths

    colors = {
        PathState.PRESENT: Status.PRESENT,
        PathState.MISSING: Status.CHANGED,
        PathState.BLOCKED: Status.BLOCKED,
    }
    report = LayoutService(default_filesystem(), get_paths()).status()
    width = max(len(spec.relative.as_posix()) for spec in LAYOUT)
    # macOS keeps config and data in one directory, which then prints as one tree.
    trees: dict[Path, list[tuple[Status, str]]] = {}
    for entry in report.entries:
        found = entry.inspection
        label = f"{found.state}: {found.reason}" if found.reason else found.state
        row = (colors[found.state], f"{entry.spec.relative.as_posix():<{width}}  {label}")
        trees.setdefault(entry.root, []).append(row)
    for root, rows in trees.items():
        echo_tree(str(root), rows)

    snapshots = "available" if report.supports_snapshots else "not available"
    click.echo(f"Database filesystem: {report.database_filesystem or 'unknown'}, snapshots {snapshots}")
    if any(entry.inspection.state is PathState.BLOCKED for entry in report.entries):
        sys.exit(1)
