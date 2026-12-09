"""Verify current-user roots and the Codex layout on the native platform."""

import sys
from pathlib import Path

import pytest

from lychd.system.paths import SystemPaths, get_config_dir, get_config_path, get_paths, get_runes_dir


@pytest.mark.unit
def test_native_layout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Resolve the native directories and fixed Codex paths without creating them.

    Args:
        tmp_path (Path): Isolated home and override root.
        monkeypatch (pytest.MonkeyPatch): Supplies the home and platform directory overrides.
    """
    home = tmp_path / "home"
    override = tmp_path / "override"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(override))
    monkeypatch.setenv("XDG_DATA_HOME", "relative")
    monkeypatch.delenv("XDG_CACHE_HOME", raising=False)
    monkeypatch.setenv("APPDATA", str(override))
    monkeypatch.setenv("LOCALAPPDATA", "relative")

    support = home / "Library/Application Support/lychd"
    local = home / "AppData/Local/lychd"
    expected = {
        "linux": SystemPaths(override / "lychd", home / ".local/share/lychd", home / ".cache/lychd"),
        "darwin": SystemPaths(support, support, home / "Library/Caches/lychd"),
        "win32": SystemPaths(override / "lychd", local, local / "Cache"),
    }

    layout = get_paths()
    assert layout == expected[sys.platform]
    assert get_config_dir() == layout.config
    assert get_config_path() == layout.config_file == layout.config / "lychd.toml"
    assert get_runes_dir() == layout.runes_dir == layout.config / "runes"
    assert not any(path.exists() for path in layout)
