"""Define the help and config-path commands shared by LychD and Litestar."""

import click

from lychd.__about__ import __version__
from lychd.config.constants import APP_NAME
from lychd.system.paths import get_config_path


@click.command("help")
def show_help() -> None:
    """Print the root command's help to stdout."""
    click.echo(click.get_current_context().find_root().get_help())


@click.command()
def config_path() -> None:
    """Print where LychD looks for lychd.toml."""
    click.echo(get_config_path())


@click.group(commands=[config_path, show_help], invoke_without_command=True, help=f"{APP_NAME} command-line interface.")
@click.version_option(version=__version__, prog_name=APP_NAME)
@click.pass_context
def cli(ctx: click.Context) -> None:
    """Show help when LychD runs without a command.

    Args:
        ctx: Click context that identifies the selected subcommand.
    """
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())
