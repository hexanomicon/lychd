"""The `lychd install` command: prepare the installation folders as the regular user."""

import os
import sys

import click


def use_color() -> bool:
    """Decide whether output gets ANSI colour.

    Returns:
        bool: True when stdout is a terminal and `NO_COLOR` is unset or empty.
    """
    return sys.stdout.isatty() and not os.environ.get("NO_COLOR")


@click.command()
@click.option("--dry-run", is_flag=True, help="Show what install would create, and change nothing.")
def install(*, dry_run: bool) -> None:
    """Create the missing installation folders and record which ones LychD created.

    Args:
        dry_run (bool): Show the plan without changing disk.

    Raises:
        click.ClickException: Run as root, or the install record cannot be read or written.
        SystemExit: Exit code 1 when a path is blocked.
    """
    from lychd.cli.layout_tree import render_install, render_status
    from lychd.system.layout import InstallPathOutcome, LayoutService, StatusPathState
    from lychd.system.layout.filesystems import default_filesystem
    from lychd.system.layout.record import RecordError
    from lychd.system.paths import get_paths

    if hasattr(os, "geteuid") and os.geteuid() == 0:
        msg = "Run lychd install as your regular user, not as root. Folders made by root would not be yours."
        raise click.ClickException(msg)

    service = LayoutService(default_filesystem(), get_paths())
    color = use_color()
    if dry_run:
        report = service.status()
        click.echo(render_status(report, color=color), color=color)
        click.echo(f"\nDry run: {len(service.plan_install())} folders would be created. Nothing was changed.")
        blocked = any(inspection.state is StatusPathState.BLOCKED for _, inspection in report.entries)
    else:
        try:
            result = service.install()
        except (RecordError, OSError) as error:
            raise click.ClickException(str(error)) from error
        click.echo(render_install(result, color=color), color=color)
        blocked = any(path.outcome is InstallPathOutcome.BLOCKED for path in result.results)
    if blocked:
        sys.exit(1)
