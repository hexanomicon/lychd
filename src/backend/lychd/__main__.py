"""Command-line entry point for LychD."""


def main() -> None:
    """Run the CLI with the process arguments."""
    from lychd.cli.commands import cli
    from lychd.config.components.logging import configure_cli_logging

    configure_cli_logging()
    cli()


if __name__ == "__main__":
    main()
