"""Verify the `lychd status` command and the layout tree renderer."""

from pathlib import Path

import click
import pytest
from click.testing import CliRunner

from lychd.cli import commands
from lychd.cli.layout_tree import render_status
from lychd.system import paths
from lychd.system.layout import LayoutService
from lychd.system.layout.filesystems import GenericFilesystem


@pytest.mark.unit
def test_status_on_fresh_roots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Every path is listed as missing, the exit code is 0 and no folder is created.

    Args:
        tmp_path (Path): Empty temporary parent of the roots.
        monkeypatch (pytest.MonkeyPatch): Points the resolver at the temporary roots.
    """
    roots = paths.SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    monkeypatch.setattr(paths, "get_paths", lambda: roots)

    result = CliRunner().invoke(commands.cli, ["status"])

    assert result.exit_code == 0, result.output
    assert result.output.count("Missing") == 11  # 10 paths plus the legend
    assert "\x1b[" not in result.output
    assert list(tmp_path.iterdir()) == []


@pytest.mark.unit
def test_status_exits_1_when_blocked(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A file where a folder belongs is reported as blocked, with exit code 1.

    Args:
        tmp_path (Path): Temporary parent of the roots.
        monkeypatch (pytest.MonkeyPatch): Points the resolver at the temporary roots.
    """
    roots = paths.SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    roots.data.mkdir()
    (roots.data / "lab").touch()
    monkeypatch.setattr(paths, "get_paths", lambda: roots)

    result = CliRunner().invoke(commands.cli, ["status"])

    assert result.exit_code == 1
    assert "Blocked: a file is in the way" in result.output


@pytest.mark.unit
def test_render_tree_with_and_without_colour() -> None:
    """The tree groups the shared macOS root once, and colour only adds ANSI codes around labels."""
    support = Path("/Users/user/Library/Application Support/lychd")
    cache = Path("/Users/user/Library/Caches/lychd")
    roots = paths.SystemPaths(support, support, cache)
    report = LayoutService(GenericFilesystem(), roots).status()

    plain = render_status(report, color=False)
    coloured = render_status(report, color=True)

    assert [line.rstrip() for line in plain.splitlines()[:12]] == [
        str(support),
        "├── runes/                                     Missing",
        "│   └── animators/                             Missing",
        "│       ├── soulstones/                        Missing",
        "│       └── portals/                           Missing",
        "├── core/                                      Missing",
        "├── compositions/                              Missing",
        "├── lab/                                       Missing",
        "└── postgres/",
        "    ├── data/                                  Missing",
        "    └── snapshots/                             Missing",
        f"{cache!s:<47}Missing",  # str() so Windows separators match
    ]
    assert plain.endswith("10 missing\n\nDatabase filesystem: unknown · snapshots not available")
    assert "\x1b[" not in plain
    assert "\x1b[" in coloured
    assert click.unstyle(coloured) == plain
