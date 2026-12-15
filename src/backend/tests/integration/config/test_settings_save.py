"""Verify settings publication against the effective configuration."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from lychd.config import settings


@pytest.mark.integration
def test_save_preserves_toml_source(settings_file: Path) -> None:
    """Preserve comments and CRLF when creating and then replacing the settings file.

    Args:
        settings_file (Path): Destination for both saves.
    """
    for port in (9251, 9252):
        document = f"# local settings\r\n[server]\r\nport = {port}\r\n[vite]\r\nport = 9250\r\n"
        settings.save_settings(document, codex=settings_file.parent)
        assert settings_file.read_bytes() == document.encode("utf-8")
    assert settings.get_settings(codex=settings_file.parent).server.port == 9252


@pytest.mark.integration
def test_conflicting_save_keeps_existing_file(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Reject an effective port collision and leave the last saved document in place.

    Args:
        settings_file (Path): Existing file that must survive a rejected change.
        monkeypatch (pytest.MonkeyPatch): Supplies an environment override that would hide the TOML collision.
    """
    original = b"# retain this configuration\n"
    settings_file.parent.mkdir()
    settings_file.write_bytes(original)
    document = "[server]\nport = 9250\n[vite]\nport = 9250\n"
    monkeypatch.setenv("VITE__PORT", "9251")
    with pytest.raises(ValidationError, match="Duplicate host-tcp-port"):
        settings.save_settings(document, codex=settings_file.parent)
    assert settings_file.read_bytes() == original
    assert list(settings_file.parent.iterdir()) == [settings_file]
