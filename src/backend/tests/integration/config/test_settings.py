"""Verify how application settings combine TOML with environment overrides."""

from pathlib import Path
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from lychd.config import settings


@pytest.mark.integration
def test_environment_overrides_one_web_setting(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Enable debug through the environment while keeping the TOML app name.

    Args:
        settings_file (Path): Isolated TOML file read by the loader.
        monkeypatch (pytest.MonkeyPatch): Sets the debug override.
    """
    settings_file.parent.mkdir()
    settings_file.write_text('[server.web]\nname = "Test daemon"\ndebug = false\n', encoding="utf-8")
    monkeypatch.setenv("SERVER__WEB__DEBUG", "true")

    web = settings.get_settings().server.web

    assert web.debug is True
    assert web.name == "Test daemon"


@pytest.mark.integration
def test_manual_edit_cannot_hide_a_reserved_port(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Detect conflicting ports in a hand-edited TOML even when an override moves Vite.

    Args:
        settings_file (Path): Isolated TOML file containing the conflict.
        monkeypatch (pytest.MonkeyPatch): Supplies the effective Vite port.
    """
    settings_file.parent.mkdir()
    settings_file.write_text("[server]\nport = 9250\n[vite]\nport = 9250\n", encoding="utf-8")
    monkeypatch.setenv("VITE__PORT", "9251")
    with pytest.raises(ValidationError, match="Duplicate host-tcp-port"):
        settings.get_settings()


@pytest.mark.integration
def test_codex_stays_locked_unless_opened_and_writable(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Take the mode from the environment only, and never promise a save that would fail.

    Args:
        settings_file (Path): Settings path whose folder does not exist at first.
        monkeypatch (pytest.MonkeyPatch): Sets the mode and simulates a read-only mount.
    """
    monkeypatch.delenv(settings.CODEX_MODE_VARIABLE, raising=False)
    assert settings.codex_mode() == "locked"

    monkeypatch.setenv(settings.CODEX_MODE_VARIABLE, "writable")
    assert settings.codex_mode() == "writable"
    settings_file.parent.mkdir()
    assert settings.codex_mode() == "writable"
    monkeypatch.setattr("os.access", Mock(return_value=False))
    assert settings.codex_mode() == "locked"
