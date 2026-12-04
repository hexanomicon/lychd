"""Verify the root CLI's help and configuration path commands."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from lychd.cli import commands
from lychd.config.constants import CONFIG_FILENAME
from lychd.system import paths


@pytest.mark.unit
@pytest.mark.parametrize("args", [[], ["help"]], ids=["no-arguments", "help-command"])
def test_cli_shows_root_help(args: list[str]) -> None:
    """Match `--help` and list config-path from either help entry point.

    Args:
        args: Arguments for bare `lychd` or the explicit `lychd help` command.
    """
    runner = CliRunner()
    result = runner.invoke(commands.cli, args)
    help_option = runner.invoke(commands.cli, ["--help"])

    assert result.exit_code == help_option.exit_code == 0
    assert result.output == help_option.output
    assert "config-path" in result.output


@pytest.mark.unit
def test_config_path_prints_only_settings_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Print one line with the settings filename joined to the config directory.

    Args:
        tmp_path: Stand-in for the user's configuration directory.
        monkeypatch: Fixture for replacing only the platform-specific directory lookup.
    """
    monkeypatch.setattr(paths, "get_config_dir", lambda: tmp_path)

    result = CliRunner().invoke(commands.cli, ["config-path"])

    assert result.exit_code == 0
    assert result.output == f"{tmp_path / CONFIG_FILENAME}\n"
