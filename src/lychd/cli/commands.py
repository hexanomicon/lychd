import logging
from typing import cast

import click

from lychd.__about__ import __version__
from lychd.system.paths import get_config_path


@click.group(invoke_without_command=True)
@click.version_option(version=__version__, prog_name="lychd")
@click.pass_context
def cli(ctx: click.Context) -> None:
    """LychD command-line interface."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


def show_help() -> None:
    """Show the available commands and options."""
    click.echo(click.get_current_context().find_root().get_help())


cli.command("help")(show_help)


@cli.command()
def config_path() -> None:
    """Show where LychD looks for lychd.toml."""
    click.echo(get_config_path())


@cli.command()
def serve() -> None:
    """Start the LychD server."""
    try:
        from litestar.cli.main import litestar_group
    except ModuleNotFoundError as exc:
        if exc.name != "litestar":
            raise
        message = "The server extra is required. In this repository, run: uv sync --locked --extra server"
        raise click.ClickException(message) from exc

    from lychd.config.components import configure_cli_logging
    from lychd.config.settings import get_settings

    try:
        server = get_settings().server
        configure_cli_logging(server.logging)
        logging.getLogger(__name__).debug(
            "Starting server on %s:%d with %d worker(s)", server.host, server.port, server.workers
        )
        args = [
            "--app",
            "lychd.app:create_app",
            "run",
            "--host",
            server.host,
            "--port",
            str(server.port),
            "--workers",
            str(server.workers),
            "--reload" if server.reload else "--no-reload",
        ]
        status = cast("click.Group", litestar_group).main(
            args,
            prog_name="lychd serve",
            standalone_mode=False,
        )
    except (OSError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc

    if isinstance(status, int) and status:
        raise click.exceptions.Exit(status)
