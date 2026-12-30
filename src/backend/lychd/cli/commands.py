"""Define the root command and the commands shared by LychD and Litestar."""

from __future__ import annotations

import os
import re
import sys
from typing import TYPE_CHECKING

import click

from lychd.__about__ import __version__
from lychd.cli.install import install
from lychd.cli.status import status
from lychd.cli.uninstall import uninstall
from lychd.config.constants import APP_NAME

if TYPE_CHECKING:
    from collections.abc import Mapping

    from lychd.config.codex import Codex


@click.command("help")
def show_help() -> None:
    """Print the root command's help to stdout."""
    click.echo(click.get_current_context().find_root().get_help())


@click.command()
def config_path() -> None:
    """Print the path to lychd.toml for the current host and user."""
    from lychd.system.paths import get_config_path

    click.echo(get_config_path())


@click.command()
@click.option("--dry-run", is_flag=True, help="Show the plan without changing any file or service.")
@click.option("--force-stop", is_flag=True, help="Stop running LychD services first instead of refusing.")
def bind(*, dry_run: bool, force_stop: bool) -> None:
    """Validate the Codex, then register its managed containers as services.

    Nothing changes unless every file is valid and no LychD service is running. Bind starts nothing.

    Args:
        dry_run (bool): Print the plan and stop.
        force_stop (bool): Stop running services before the change. They stay stopped.

    Raises:
        click.ClickException: The configuration is invalid, services are running, or registration fails.
    """
    try:
        from lychd.config.codex import read_codex
        from lychd.system.containers.definitions import DeploymentError
        from lychd.system.containers.deployment import build_deployment
        from lychd.system.containers.images import pin_local_images
        from lychd.system.containers.policy import check_policy
        from lychd.system.containers.quadlet import QuadletWriter
    except ImportError as error:
        message = f"bind needs the server dependencies (pip install 'lychd[server]'): {error}"
        raise click.ClickException(message) from None
    from lychd.system.paths import get_paths

    paths = get_paths()
    codex, problems = read_codex(paths.config)
    problems.extend(check_policy(codex, paths))
    files: dict[str, str] = {}
    notes: tuple[str, ...] = ()
    try:
        deployment = pin_local_images(build_deployment(codex, paths))
        notes = deployment.notes
        files = QuadletWriter().render(deployment)
    except DeploymentError as error:
        problems.extend(error.problems)
    if problems:
        lines = "\n".join(click.style(f"  {problem}", fg="red") for problem in problems)
        message = f"Nothing was changed.\n{lines}"
        raise click.ClickException(message)

    _register(files, dry_run=dry_run, force_stop=force_stop)
    _show_animators(codex)
    for note in notes:
        click.echo(f"Warning: {note}", err=True)


@click.command()
@click.option("--dry-run", is_flag=True, help="Show what would be removed without changing anything.")
def unbind(*, dry_run: bool) -> None:
    """Stop and unregister every service that bind registered.

    The Codex, database files, credentials and images stay in place. Run bind to register again.

    Args:
        dry_run (bool): Print the plan and stop.

    Raises:
        click.ClickException: A service cannot be stopped or unregistered.
    """
    _register({}, dry_run=dry_run, force_stop=True)


def _register(files: Mapping[str, str], *, dry_run: bool, force_stop: bool) -> None:
    """Plan or apply a set of service definitions and print the result.

    Args:
        files (Mapping[str, str]): Definitions keyed by file name. Empty removes every service.
        dry_run (bool): Only compare with the registered services.
        force_stop (bool): Stop running services instead of refusing.

    Raises:
        click.ClickException: The platform is unsupported, the command runs as root, services are
            running, or registration fails.
    """
    from lychd.cli.output import Status, echo_tree
    from lychd.system.paths import get_paths
    from lychd.system.services.registration import Change, RegistrationError, ServicesRunningError
    from lychd.system.services.systemd import SystemdRegistrar

    if sys.platform != "linux":
        message = "Service registration supports only Linux with systemd so far."
        raise click.ClickException(message)
    if os.geteuid() == 0:
        message = "Run this command as the user who owns the services, not as root."
        raise click.ClickException(message)

    registrar = SystemdRegistrar(get_paths().config.parent)
    try:
        plan = registrar.plan(files) if dry_run else registrar.apply(files, force_stop=force_stop)
    except ServicesRunningError as error:
        message = (
            f"{error}. Nothing was changed.\n"
            f"Stop them with: systemctl --user stop {' '.join(error.services)}\n"
            "Or run bind again with --force-stop."
        )
        raise click.ClickException(click.style(message, fg="red")) from None
    except (OSError, RegistrationError) as error:
        raise click.ClickException(click.style(str(error), fg="red")) from None

    colors = {
        Change.CREATED: Status.CREATED,
        Change.CHANGED: Status.CHANGED,
        Change.PRESENT: Status.PRESENT,
        Change.REMOVED: Status.CHANGED,
    }
    running = "running now" if dry_run else "stopped"
    if dry_run:
        click.echo("Dry run: nothing was changed. The real run would report:")
    if not plan:
        click.echo("No services are registered.")
    echo_tree(
        f"{registrar.directory} (systemd user services)",
        [
            (
                colors[item.change],
                f"{item.path.name} → {item.service}: {item.change.value}{', ' + running if item.running else ''}",
            )
            for item in plan
        ],
    )
    containers = [item for item in plan if item.running and item.path.suffix == ".container"]
    if dry_run and containers and not force_stop:
        click.secho("The real run would refuse while services are running, unless --force-stop is set.", fg="red")
    stopped = [item.service for item in containers if item.change is not Change.REMOVED]
    if stopped and not dry_run:
        click.echo(f"Start the stopped services again with: systemctl --user start {' '.join(stopped)}")


def _show_animators(codex: Codex) -> None:
    """Print who runs each Animator.

    Args:
        codex (Codex): Validated settings and runes.
    """
    from lychd.cli.output import Status, echo_tree
    from lychd.config.runes.animation import AnimatorConfig, SoulstoneConfig
    from lychd.system.containers.deployment import soulstone_id

    rows: list[tuple[Status, str]] = []
    for rune in codex.runes_of(AnimatorConfig):
        if not isinstance(rune, SoulstoneConfig):
            runner = "remote Portal, no local service"
        else:
            runner = f"Quadlet {soulstone_id(rune.name)}.container"
        rows.append((Status.PRESENT, f"{rune.name}: {runner}"))
    echo_tree("Animators", rows)


COMMANDS: tuple[click.Command, ...] = (bind, config_path, install, show_help, status, unbind, uninstall)
for _command in COMMANDS:
    # The Args and Raises sections of a docstring are for developers, not for --help.
    _command.help = re.split(r"\n\n(?:Args|Raises):", _command.help or "")[0]


@click.group(commands=COMMANDS, invoke_without_command=True, help=f"{APP_NAME} command-line interface.")
@click.version_option(version=__version__, prog_name=APP_NAME)
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Turn colors off when NO_COLOR is set, and show help when LychD runs without a command.

    Args:
        ctx (click.Context): Context for the root group, including the selected subcommand, if any.
    """
    if os.environ.get("NO_COLOR"):
        ctx.color = False
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())
