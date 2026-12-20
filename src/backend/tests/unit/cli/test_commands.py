"""Verify the standalone help command and that config-path is gone."""

import pytest
from click.testing import CliRunner

from lychd.cli import commands


@pytest.mark.unit
@pytest.mark.parametrize("args", [[], ["help"]], ids=["no-arguments", "help-command"])
def test_cli_shows_root_help(args: list[str]) -> None:
    """Match `--help` and list install and status from either help entry point.

    Args:
        args (list[str]): Arguments for bare `lychd` or the explicit `lychd help` command.
    """
    runner = CliRunner()
    result = runner.invoke(commands.cli, args)
    help_option = runner.invoke(commands.cli, ["--help"])

    assert result.exit_code == help_option.exit_code == 0
    assert result.output == help_option.output
    assert "install" in result.output
    assert "status" in result.output
    assert "config-path" not in result.output
