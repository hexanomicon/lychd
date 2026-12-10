"""Define the help, config-path and bind commands shared by LychD and Litestar."""

from pathlib import Path

import click

from lychd.__about__ import __version__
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


@click.command()
@click.option(
    "--output",
    type=click.Path(file_okay=False, path_type=Path),
    default=None,
    help="Directory for the generated files. Defaults to assembly/quadlet under the cache directory.",
)
def bind(output: Path | None) -> None:
    """Validate lychd.toml and the runes, then generate Podman Quadlets for the managed containers.

    Prints the path of each generated file. Writes nothing unless every file is valid.

    Args:
        output (Path | None): Directory to replace with the generated files, or None for the default.

    Raises:
        click.ClickException: The configuration is invalid or the output directory cannot be replaced.
    """
    try:
        from lychd.config.codex import CodexError, load_codex
        from lychd.system.constants import PATH_QUADLET_DIR
        from lychd.system.containers.definitions import DeploymentError
        from lychd.system.containers.deployment import build_deployment
        from lychd.system.containers.output import replace_directory
        from lychd.system.containers.quadlet import QuadletWriter
        from lychd.system.paths import get_paths
    except ImportError as error:
        message = f"bind needs the server dependencies (pip install 'lychd[server]'): {error}"
        raise click.ClickException(message) from None

    paths = get_paths()
    try:
        deployment = build_deployment(load_codex(paths.config), paths)
        files = QuadletWriter().render(deployment)
    except (CodexError, DeploymentError) as error:
        message = "Nothing was generated.\n" + "\n".join(f"  {problem}" for problem in error.problems)
        raise click.ClickException(message) from None

    # Warnings go to stderr even when no logging is configured, so stdout stays a list of paths.
    for note in deployment.notes:
        click.echo(f"Warning: {note}", err=True)
    try:
        written = replace_directory(output or paths.cache / PATH_QUADLET_DIR, files)
    except (OSError, ValueError) as error:
        raise click.ClickException(str(error)) from None
    for path in written:
        click.echo(path)


COMMANDS: tuple[click.Command, ...] = (bind, config_path, show_help)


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
