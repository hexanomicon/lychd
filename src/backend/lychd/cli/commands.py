"""Define the help, config-path and status commands shared by LychD and Litestar."""

import click

from lychd.__about__ import __version__
from lychd.cli.status import status
from lychd.config.constants import APP_NAME


@click.command("help")
def show_help() -> None:
    """Print the root command's help to stdout."""
    click.echo(click.get_current_context().find_root().get_help())


@click.command()
def config_path() -> None:
    """Print the path to lychd.toml for the current host and user."""
    from lychd.system.paths import get_config_path

    click.echo(get_config_path())


COMMANDS: tuple[click.Command, ...] = (config_path, show_help, status)


@click.group(commands=COMMANDS, invoke_without_command=True, help=f"{APP_NAME} command-line interface.")
@click.version_option(version=__version__, prog_name=APP_NAME)
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Show help when LychD runs without a command.

    Args:
        ctx (click.Context): Context for the root group, including the selected subcommand, if any.
    """
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())
