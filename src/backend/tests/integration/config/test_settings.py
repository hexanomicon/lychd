"""Verify how application settings combine TOML with environment overrides."""

from pathlib import Path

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
