"""Verify the standalone help and config-path commands."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from lychd.cli import commands
from lychd.system import paths


@pytest.mark.unit
@pytest.mark.parametrize("args", [[], ["help"]], ids=["no-arguments", "help-command"])
def test_cli_shows_root_help(args: list[str]) -> None:
    """Match `--help` and list config-path from either help entry point.

    Args:
        args (list[str]): Arguments for bare `lychd` or the explicit `lychd help` command.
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
        tmp_path (Path): Temporary parent of the resolved layout directories.
        monkeypatch (pytest.MonkeyPatch): Provides an isolated runtime layout.
    """
    config = tmp_path / "config"
    monkeypatch.setattr(paths, "get_paths", lambda: paths.SystemPaths(config, tmp_path / "data", tmp_path / "cache"))

    result = CliRunner().invoke(commands.cli, ["config-path"])

    assert result.exit_code == 0
    assert result.stdout == f"{config / 'lychd.toml'}\n"
    assert result.stderr == ""
