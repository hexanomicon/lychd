"""Verify settings publication against both the stored and effective configuration."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from lychd.config import settings


@pytest.mark.integration
def test_save_preserves_toml_source(settings_file: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Preserve comments and CRLF when creating and then replacing the settings file.

    Args:
        settings_file (Path): Destination for both saves.
        monkeypatch (pytest.MonkeyPatch): Supplies the effective server port.
    """
    monkeypatch.setenv("SERVER__PORT", "9251")
    for port in (9250, 9252):
        document = f"# local settings\r\n[server]\r\nport = {port}\r\n"
        settings.save_settings(document)
        assert settings_file.read_bytes() == document.encode("utf-8")
    assert settings.get_settings().server.port == 9251


@pytest.mark.integration
@pytest.mark.parametrize(
    ("vite_port", "override_port"),
    [(9250, "9251"), (9251, "9250")],
    ids=["collision-in-file-only", "collision-after-environment-override"],
)
def test_conflicting_save_keeps_existing_file(
    settings_file: Path, monkeypatch: pytest.MonkeyPatch, vite_port: int, override_port: str
) -> None:
    """Reject either kind of collision and leave the last saved document in place.

    Args:
        settings_file (Path): Existing file that must survive a rejected change.
        monkeypatch (pytest.MonkeyPatch): Applies the Vite port override.
        vite_port (int): Vite port declared by the proposed TOML document.
        override_port (str): Vite port supplied by the process environment.
    """
    original = b"# retain this configuration\n"
    settings_file.parent.mkdir()
    settings_file.write_bytes(original)
    document = f"[server]\nport = 9250\n[vite]\nport = {vite_port}\n"
    monkeypatch.setenv("VITE__PORT", override_port)
    with pytest.raises(ValidationError, match="Duplicate host-tcp-port"):
        settings.save_settings(document)
    assert settings_file.read_bytes() == original
    assert list(settings_file.parent.iterdir()) == [settings_file]
