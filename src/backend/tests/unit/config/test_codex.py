"""Verify loading lychd.toml and the runes as one validated configuration."""

from pathlib import Path

import pytest

from lychd.config.codex import CodexError, load_codex
from lychd.config.runes.animation import PortalConfig, SoulstoneConfig

SOULSTONES = Path("runes/animator/soulstones")
PORTALS = Path("runes/animator/portals")


def _write(root: Path, relative: Path | str, text: str) -> None:
    """Write one file under the Codex, creating its directories.

    Args:
        root (Path): Codex directory.
        relative (Path | str): Path under the Codex.
        text (str): File contents.
    """
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.mark.unit
def test_empty_codex_uses_defaults(tmp_path: Path) -> None:
    """Load default settings and no runes when nothing has been written.

    Args:
        tmp_path (Path): Empty Codex directory.
    """
    codex = load_codex(tmp_path)

    assert codex.settings.server.port == 7134
    assert codex.runes == {}


@pytest.mark.unit
def test_runes_load_by_directory(tmp_path: Path) -> None:
    """Validate each file with the schema of its directory and key it by its Codex path.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, "lychd.toml", "[server]\nport = 7200\n")
    _write(tmp_path, SOULSTONES / "qwen.toml", 'name = "qwen"\nport = 8100\n')
    _write(tmp_path, PORTALS / "openai.toml", 'name = "openai"\nprovider_name = "openai"\n')

    codex = load_codex(tmp_path)

    assert codex.settings.server.port == 7200
    assert list(codex.runes) == ["runes/animator/portals/openai.toml", "runes/animator/soulstones/qwen.toml"]
    assert [rune.name for rune in codex.runes_of(SoulstoneConfig)] == ["qwen"]
    assert [rune.name for rune in codex.runes_of(PortalConfig)] == ["openai"]


@pytest.mark.unit
def test_every_problem_is_reported_together(tmp_path: Path) -> None:
    """Report invalid TOML, failed validation and misplaced files in one error.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, "lychd.toml", "[server\n")
    _write(tmp_path, SOULSTONES / "bad-name.toml", 'name = "Not Valid"\n')
    _write(tmp_path, SOULSTONES / "extra.toml", 'name = "extra"\nunknown = 1\n')
    _write(tmp_path, "runes/stray.toml", 'name = "stray"\n')

    with pytest.raises(CodexError) as caught:
        load_codex(tmp_path)

    problems = caught.value.problems
    assert len(problems) == 4
    assert problems[0].startswith("lychd.toml: invalid TOML")
    assert any(problem.startswith("runes/animator/soulstones/bad-name.toml: name:") for problem in problems)
    assert any(problem.startswith("runes/animator/soulstones/extra.toml: unknown:") for problem in problems)
    assert any(problem.startswith("runes/stray.toml: not in a rune directory") for problem in problems)


@pytest.mark.unit
def test_reservations_are_checked_across_files(tmp_path: Path) -> None:
    """Reject a rune port taken by lychd.toml and an animator name used twice.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, SOULSTONES / "a.toml", 'name = "same"\nport = 7134\n')
    _write(tmp_path, PORTALS / "b.toml", 'name = "same"\nprovider_name = "openai"\n')

    with pytest.raises(CodexError) as caught:
        load_codex(tmp_path)

    message = str(caught.value)
    assert "host-tcp-port reservation at lychd.toml.server.port, runes/animator/soulstones/a.toml.port" in message
    assert (
        "animator-name reservation at runes/animator/portals/b.toml.name, runes/animator/soulstones/a.toml.name"
        in message
    )


@pytest.mark.unit
def test_environment_overrides_are_ignored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Describe the files, not the current process's environment.

    Args:
        tmp_path (Path): Codex directory.
        monkeypatch (pytest.MonkeyPatch): Sets an override that must not apply.
    """
    monkeypatch.setenv("SERVER__PORT", "9999")

    assert load_codex(tmp_path).settings.server.port == 7134
