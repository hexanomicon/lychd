"""The read-only `lychd status` command."""

import sys

import click

from lychd.system.layout import StatusPathState


@click.command()
def status() -> None:
    """Show each installation folder as present, missing or blocked, without changing anything.

    Raises:
        SystemExit: Exit code 1 when a path is blocked.
    """
    from lychd.cli.install import use_color
    from lychd.cli.layout_tree import render_status
    from lychd.system.layout import LayoutService
    from lychd.system.layout.filesystems import default_filesystem
    from lychd.system.paths import get_paths

    report = LayoutService(default_filesystem(), get_paths()).status()
    color = use_color()
    click.echo(render_status(report, color=color), color=color)
    if any(inspection.state is StatusPathState.BLOCKED for _, inspection in report.entries):
        sys.exit(1)
