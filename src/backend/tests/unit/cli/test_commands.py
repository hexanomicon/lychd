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


@pytest.fixture
def layout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> paths.SystemPaths:
    """Point the CLI at empty configuration and cache directories.

    Args:
        tmp_path (Path): Temporary parent of the layout directories.
        monkeypatch (pytest.MonkeyPatch): Replaces the path lookup for the test.

    Returns:
        paths.SystemPaths: The isolated layout.
    """
    resolved = paths.SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    monkeypatch.setattr(paths, "get_paths", lambda: resolved)
    return resolved


@pytest.mark.unit
def test_bind_prints_generated_files(layout: paths.SystemPaths) -> None:
    """Write the default Vessel Quadlet and list each file on stdout.

    Args:
        layout (paths.SystemPaths): Isolated configuration and cache directories.
    """
    result = CliRunner().invoke(commands.cli, ["bind"])

    output = layout.cache / "assembly" / "quadlet"
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [str(output / "lychd-vessel.container"), str(output / "lychd.network")]


@pytest.mark.unit
def test_bind_reports_problems_and_writes_nothing(layout: paths.SystemPaths, tmp_path: Path) -> None:
    """Exit with every problem listed and leave the output directory absent.

    Args:
        layout (paths.SystemPaths): Isolated configuration and cache directories.
        tmp_path (Path): Parent of the requested output directory.
    """
    rune = layout.config / "runes" / "animator" / "soulstones" / "qwen.toml"
    rune.parent.mkdir(parents=True)
    rune.write_text('name = "qwen"\nport = 7134\n')

    result = CliRunner().invoke(commands.cli, ["bind", "--output", str(tmp_path / "out")])

    assert result.exit_code == 1
    assert "Nothing was generated." in result.stderr
    assert "runes/animator/soulstones/qwen.toml.port" in result.stderr
    assert not (tmp_path / "out").exists()
