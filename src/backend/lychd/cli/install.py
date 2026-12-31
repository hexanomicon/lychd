"""Define the `lychd install` command."""

from __future__ import annotations

import os
import sys
from typing import TYPE_CHECKING

import click

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from lychd.cli.output import Status
    from lychd.system.layout.admin import AdminStep


def refuse_root(command: str) -> None:
    """Stop before any change when the command runs as root.

    Args:
        command (str): Command name for the message.

    Raises:
        click.ClickException: The effective user is root.
    """
    if sys.platform != "win32" and os.geteuid() == 0:
        message = f"Run lychd {command} as the user who owns LychD, not as root or with sudo."
        raise click.ClickException(message)


def show_admin_steps(steps: Sequence[AdminStep], private: Path, command: str, *options: str) -> None:
    """Write the administrator script and explain how to continue. Does nothing without steps.

    Args:
        steps (Sequence[AdminStep]): Commands for the script.
        private (Path): The `reactor/` folder, where the script belongs.
        command (str): LychD command to run again afterwards.
        options (str): Flags of this run. Leaving out a --keep flag would delete more on the rerun.

    Raises:
        click.ClickException: The script cannot be written.
    """
    from shlex import quote

    from lychd.cli.output import Status
    from lychd.system.layout.admin import write_script

    if not steps:
        return
    try:
        script = write_script(steps, f"admin-{command}.sh", private)
    except OSError as error:
        message = f"The administrator script cannot be written: {error}"
        raise click.ClickException(message) from None
    click.secho("Some steps need administrator privileges:", fg=Status.NEEDS_ADMIN.value)
    for step in steps:
        click.echo(f"  {step.reason}")
    click.echo("Review the script, run it, then continue as the same user:")
    click.echo(
        f"  less {quote(str(script))}\n  sudo sh {quote(str(script))}\n  {' '.join(('lychd', command, *options))}"
    )


@click.command()
def install() -> None:
    """Create the folders and starter files that LychD needs. Safe to run again.

    Raises:
        click.ClickException: The command runs as root or lacks the server dependencies.
        SystemExit: Exit code 1 when a path is blocked or a step needs an administrator.
    """
    refuse_root("install")
    try:
        from lychd.config.seed import seed_codex
    except ImportError as error:
        message = f"install needs the server dependencies (pip install 'lychd[server]'): {error}"
        raise click.ClickException(message) from None
    from lychd.cli.output import Status, echo_tree
    from lychd.system.constants import PATH_REACTOR_DIR
    from lychd.system.layout.filesystems import default_filesystem
    from lychd.system.layout.install import InstallOutcome, install_layout
    from lychd.system.paths import get_paths

    colors = {
        InstallOutcome.CREATED: Status.CREATED,
        InstallOutcome.PRESENT: Status.PRESENT,
        InstallOutcome.NEEDS_ADMIN: Status.NEEDS_ADMIN,
        InstallOutcome.BLOCKED: Status.BLOCKED,
    }
    roots = get_paths()
    report = install_layout(default_filesystem(), roots, seed_codex)
    width = max(len(result.relative.as_posix()) for result in report.results)
    trees: dict[Path, list[tuple[Status, str]]] = {}
    for result in report.results:
        label = f"{result.outcome}: {result.reason}" if result.reason else result.outcome
        row = (colors[result.outcome], f"{result.relative.as_posix():<{width}}  {label}")
        trees.setdefault(result.root, []).append(row)
    for root, rows in trees.items():
        echo_tree(str(root), rows)
    if report.hint:
        click.secho(f"Hint: {report.hint}", fg="blue")
    private = roots.data / PATH_REACTOR_DIR
    show_admin_steps(report.steps, private, "install")
    if not report.complete:
        sys.exit(1)
    # The steps of an earlier run are done.
    (private / "admin-install.sh").unlink(missing_ok=True)
