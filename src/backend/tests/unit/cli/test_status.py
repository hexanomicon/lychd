"""Verify the output and exit codes of `lychd status`."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from lychd.cli import commands
from lychd.system import paths


@pytest.mark.unit
def test_status_labels_every_folder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Label folders in plain text and exit with 0 while nothing is blocked.

    Args:
        tmp_path (Path): Temporary parent of the user directories.
        monkeypatch (pytest.MonkeyPatch): Points the CLI at the temporary directories.
    """
    shared = tmp_path / "shared"
    (shared / "lab").mkdir(parents=True)
    monkeypatch.setattr(paths, "get_paths", lambda: paths.SystemRoots(shared, shared, tmp_path / "cache"))

    result = CliRunner().invoke(commands.cli, ["status"])

    lines = [line.split() for line in result.output.splitlines()]
    assert result.exit_code == 0
    assert result.output.count(f"{shared}\n") == 1
    assert ["├──", "lab", "present"] in lines
    assert ["├──", "postgres/data", "missing"] in lines
    assert ["└──", ".", "missing"] in lines


@pytest.mark.unit
def test_status_fails_when_blocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Name the obstacle, exit with 1, and respect NO_COLOR.

    Args:
        tmp_path (Path): Temporary parent of the user directories.
        monkeypatch (pytest.MonkeyPatch): Points the CLI at the temporary directories.
    """
    roots = paths.SystemRoots(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    roots.data.mkdir()
    (roots.data / "lab").touch()
    monkeypatch.setattr(paths, "get_paths", lambda: roots)
    monkeypatch.delenv("NO_COLOR", raising=False)
    runner = CliRunner()

    colored = runner.invoke(commands.cli, ["status"], color=True)
    plain = runner.invoke(commands.cli, ["status"], color=True, env={"NO_COLOR": "1"})

    assert colored.exit_code == plain.exit_code == 1
    assert "blocked: lab is not a directory" in plain.output
    assert "\x1b[" in colored.output
    assert "\x1b[" not in plain.output
