"""Run the real `lychd install` command twice on temporary roots."""

from pathlib import Path

import pytest
from click.testing import CliRunner

from lychd.cli import commands, install
from lychd.system import paths


@pytest.fixture
def roots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> paths.SystemPaths:
    """Point the resolver at fresh temporary roots.

    Args:
        tmp_path (Path): Temporary parent of the roots.
        monkeypatch (pytest.MonkeyPatch): Replaces the resolver.

    Returns:
        paths.SystemPaths: Roots that do not exist yet.
    """
    resolved = paths.SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    monkeypatch.setattr(paths, "get_paths", lambda: resolved)
    return resolved


@pytest.mark.integration
def test_install_twice(roots: paths.SystemPaths) -> None:
    """The first run creates every folder, the second finds them all present.

    Args:
        roots (paths.SystemPaths): Fresh temporary roots.
    """
    runner = CliRunner()

    first = runner.invoke(commands.cli, ["install"])
    assert first.exit_code == 0, first.output
    assert "10 created" in first.output
    assert (roots.data / "postgres/snapshots").is_dir()

    second = runner.invoke(commands.cli, ["install"])
    assert second.exit_code == 0, second.output
    assert "10 already present" in second.output
    assert "Created" in second.output  # legend only
    assert second.output.count("Created") == 1


@pytest.mark.integration
def test_dry_run_changes_nothing(roots: paths.SystemPaths, tmp_path: Path) -> None:
    """The dry run shows every folder missing and creates nothing.

    Args:
        roots (paths.SystemPaths): Fresh temporary roots.
        tmp_path (Path): Their parent, which must stay empty.
    """
    result = CliRunner().invoke(commands.cli, ["install", "--dry-run"])

    assert result.exit_code == 0, result.output
    assert "Dry run: 10 folders would be created. Nothing was changed." in result.output
    assert list(tmp_path.iterdir()) == []
    assert not roots.config.exists()


@pytest.mark.integration
def test_blocked_path_exits_1(roots: paths.SystemPaths) -> None:
    """A file in the way is reported and the command exits with 1.

    Args:
        roots (paths.SystemPaths): Fresh temporary roots.
    """
    roots.data.mkdir()
    (roots.data / "lab").touch()

    result = CliRunner().invoke(commands.cli, ["install"])

    assert result.exit_code == 1
    assert "Blocked: a file is in the way" in result.output
    assert "9 created" in result.output


@pytest.mark.integration
def test_root_is_refused(roots: paths.SystemPaths, monkeypatch: pytest.MonkeyPatch) -> None:
    """Running as root stops before touching disk, with the reason on stderr.

    Args:
        roots (paths.SystemPaths): Fresh temporary roots.
        monkeypatch (pytest.MonkeyPatch): Pretends the effective user is root.
    """
    monkeypatch.setattr(install.os, "geteuid", lambda: 0, raising=False)

    result = CliRunner().invoke(commands.cli, ["install"])

    assert result.exit_code == 1
    assert "not as root" in result.stderr
    assert not roots.config.exists()


@pytest.mark.integration
def test_config_path_is_gone() -> None:
    """The review removed `lychd config-path`."""
    assert CliRunner().invoke(commands.cli, ["config-path"]).exit_code == 2
