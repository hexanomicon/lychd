"""Verify that application settings come from the selected Codex."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from lychd.config import settings
from lychd.system.paths import SystemPaths


@pytest.mark.integration
def test_toml_web_settings_ignore_environment(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Load the TOML web settings when the process requests a different debug mode.

    Args:
        settings_file (Path): Isolated TOML file read by the loader.
        monkeypatch (pytest.MonkeyPatch): Sets the debug override.
    """
    settings_file.parent.mkdir()
    settings_file.write_text('[server.web]\nname = "Test daemon"\ndebug = false\n', encoding="utf-8")
    monkeypatch.setenv("SERVER__WEB__DEBUG", "true")

    web = settings.get_settings(codex=settings_file.parent).server.web

    assert web.debug is False
    assert web.name == "Test daemon"


@pytest.mark.integration
def test_mounts_load_from_lychd_table(settings_file: Path) -> None:
    """Load mounts from the existing TOML table.

    Args:
        settings_file (Path): Isolated TOML file read by the loader.
    """
    settings_file.parent.mkdir()
    settings_file.write_text('[lychd]\nmodels_dir = "models"\nlibrary_sources = ["library"]\n', encoding="utf-8")
    mounts = settings.get_settings(codex=settings_file.parent).mounts

    assert mounts.models_dir == Path("models")
    assert mounts.library_sources == [Path("library")]


@pytest.mark.integration
def test_environment_cannot_hide_port_conflicts(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Report a TOML port collision even if an old environment override would resolve it.

    Args:
        settings_file (Path): Isolated TOML file containing the conflict.
        monkeypatch (pytest.MonkeyPatch): Supplies a conflicting environment input.
    """
    settings_file.parent.mkdir()
    settings_file.write_text("[server]\nport = 9250\n[vite]\nport = 9250\n", encoding="utf-8")
    monkeypatch.setenv("VITE__PORT", "9251")
    with pytest.raises(ValidationError, match=r"Duplicate host-tcp-port reservation at server\.port, vite\.port"):
        settings.get_settings(codex=settings_file.parent)


@pytest.mark.integration
def test_selected_codex_requires_its_settings_file(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Report a missing deployment file even if user discovery can find another Codex.

    Args:
        settings_file (Path): File missing from the selected Codex.
        monkeypatch (pytest.MonkeyPatch): Supplies a usable default user Codex.
    """
    default_codex = settings_file.parent.with_name("default")
    default_codex.mkdir()
    (default_codex / settings_file.name).write_text('[server.web]\nname = "other"\n', encoding="utf-8")
    monkeypatch.setattr(
        "lychd.system.paths.get_paths", lambda: SystemPaths(default_codex, default_codex, default_codex)
    )
    assert settings.get_settings().server.web.name == "other"

    with pytest.raises(FileNotFoundError) as error:
        settings.get_settings(codex=settings_file.parent)
    assert error.value.filename == str(settings_file)
