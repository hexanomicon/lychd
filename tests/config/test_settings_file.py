"""Verify edits to the shared-folder lists in lychd.toml."""

import tomllib
from pathlib import Path

import pytest

from lychd.config import settings
from lychd.config.settings_file import SettingsFileError, add_entry, remove_entry


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point the home folder at a temporary folder with a Documents folder inside.

    Args:
        tmp_path: Temporary directory for this test.
        monkeypatch: Fixture for setting HOME.

    Returns:
        The temporary home folder.
    """
    folder = tmp_path.resolve() / "home"
    (folder / "Documents").mkdir(parents=True)
    monkeypatch.setenv("HOME", str(folder))
    return folder


def _lists(config_file: Path) -> dict[str, list[str]]:
    """Read both shared-folder lists back with the standard TOML reader.

    Args:
        config_file: The settings file.

    Returns:
        The `library_sources` and `work_sources` lists, empty if absent.
    """
    section = tomllib.loads(config_file.read_text(encoding="utf-8")).get("lychd", {})
    return {key: section.get(key, []) for key in ("library_sources", "work_sources")}


@pytest.mark.unit
def test_add_creates_the_file_and_stores_home_relative_paths(tmp_path: Path, home: Path) -> None:
    """Create lychd.toml and its folder, storing a path under home as `~/…`."""
    config_file = tmp_path / "codex" / "lychd.toml"

    entry = add_entry(config_file, "library_sources", home / "Documents")

    assert entry == "~/Documents"
    assert _lists(config_file) == {"library_sources": ["~/Documents"], "work_sources": []}
    assert "work_sources" not in config_file.read_text(encoding="utf-8")


@pytest.mark.unit
def test_add_keeps_comments_and_other_settings(tmp_path: Path, home: Path) -> None:
    """Edit only the list, leaving comments and other sections in place."""
    config_file = tmp_path / "lychd.toml"
    config_file.write_text('# my settings\n[server.web]\nname = "mine"  # keep\n', encoding="utf-8")
    config_file.chmod(0o640)

    add_entry(config_file, "library_sources", home / "Documents")

    text = config_file.read_text(encoding="utf-8")
    assert "# my settings" in text
    assert 'name = "mine"  # keep' in text
    assert config_file.stat().st_mode & 0o777 == 0o640


@pytest.mark.unit
def test_same_location_is_stored_once(tmp_path: Path, home: Path) -> None:
    """Treat `~/Documents` and its absolute path as one entry."""
    config_file = tmp_path / "lychd.toml"
    config_file.write_text('[lychd]\nlibrary_sources = ["~/Documents"]\n', encoding="utf-8")

    add_entry(config_file, "library_sources", home / "Documents")

    assert _lists(config_file)["library_sources"] == ["~/Documents"]


@pytest.mark.unit
def test_adding_with_the_other_mode_moves_the_entry(tmp_path: Path, home: Path) -> None:
    """Switch a read-only entry to read-write in one call."""
    config_file = tmp_path / "lychd.toml"
    add_entry(config_file, "library_sources", home / "Documents")

    add_entry(config_file, "work_sources", home / "Documents")

    assert _lists(config_file) == {"library_sources": [], "work_sources": ["~/Documents"]}


@pytest.mark.unit
def test_remove_reports_whether_anything_changed(tmp_path: Path, home: Path) -> None:
    """Remove an entry once; a second removal finds nothing."""
    config_file = tmp_path / "lychd.toml"
    add_entry(config_file, "work_sources", home / "Documents")

    assert remove_entry(config_file, home / "Documents") is True
    assert remove_entry(config_file, home / "Documents") is False
    assert remove_entry(tmp_path / "missing.toml", home / "Documents") is False


@pytest.mark.unit
@pytest.mark.parametrize("content", ["[lychd\n", '[lychd]\nlibrary_sources = "~/Documents"\n', 'lychd = "x"\n'])
def test_broken_settings_are_reported(tmp_path: Path, home: Path, content: str) -> None:
    """Refuse to edit invalid TOML or lists with the wrong shape, and leave the file alone."""
    config_file = tmp_path / "lychd.toml"
    config_file.write_text(content, encoding="utf-8")

    with pytest.raises(SettingsFileError):
        add_entry(config_file, "library_sources", home / "Documents")
    assert config_file.read_text(encoding="utf-8") == content


@pytest.mark.integration
def test_settings_load_the_added_entry(tmp_path: Path, home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Load an entry written by add_entry through the normal settings loader."""
    config_file = tmp_path / "lychd.toml"
    add_entry(config_file, "library_sources", home / "Documents")
    monkeypatch.setattr(settings, "get_config_path", lambda: config_file)

    assert settings.get_settings().lychd.library_sources == [home / "Documents"]
