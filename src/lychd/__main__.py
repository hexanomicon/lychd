"""Command-line entry point for LychD."""

from lychd.cli.commands import cli


def main() -> None:
    """Run the CLI with the process arguments."""
    cli()


if __name__ == "__main__":
    main()
