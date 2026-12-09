"""Verify how application settings combine TOML with environment overrides."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from lychd.config import settings
from lychd.config.constants import CONFIG_FILENAME


@pytest.mark.integration
def test_environment_overrides_one_web_setting(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Enable debug through the environment while keeping the TOML app name.

    The TOML disables debug and sets the name to `Test daemon`.
    `SERVER__WEB__DEBUG` changes only debug.

    Args:
        tmp_path: Directory for the temporary settings file.
        monkeypatch: Fixture for pointing the loader at the temporary file.
    """
    config_file = tmp_path / CONFIG_FILENAME
    config_file.write_text('[server.web]\nname = "Test daemon"\ndebug = false\n', encoding="utf-8")
    monkeypatch.setattr(settings, "get_config_path", lambda: config_file)

    with patch.dict(os.environ, {"SERVER__WEB__DEBUG": "true"}, clear=True):
        web = settings.get_settings().server.web

    assert web.debug is True
    assert web.name == "Test daemon"


@pytest.mark.integration
def test_shared_folders_and_commands_load_from_toml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Expand `~` in shared folders and keep the switched-on commands from lychd.toml.

    Args:
        tmp_path: Directory for the temporary settings file.
        monkeypatch: Fixture for pointing the loader at the temporary file.
    """
    config_file = tmp_path / CONFIG_FILENAME
    config_file.write_text(
        '[lychd]\nlibrary_sources = ["~/Documents/References"]\n\n'
        '[execution]\nallowed_commands = ["ls", "cat", "ls"]\ntimeout_seconds = 30\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(settings, "get_config_path", lambda: config_file)

    with patch.dict(os.environ, {}, clear=True):
        loaded = settings.get_settings()

    assert loaded.lychd.library_sources == [Path.home() / "Documents" / "References"]
    assert loaded.execution.allowed_commands == ["ls", "cat"]
    assert loaded.execution.timeout_seconds == 30


@pytest.mark.unit
def test_command_outside_the_catalog_is_rejected() -> None:
    """Refuse a command name that is not in the LychD catalog."""
    with pytest.raises(ValidationError, match="not in the LychD command catalog: python"):
        settings.ExecutionSettings(allowed_commands=["ls", "python"])


@pytest.mark.unit
def test_relative_shared_folder_is_rejected() -> None:
    """Refuse a shared folder that is neither absolute nor under `~`."""
    with pytest.raises(ValidationError, match="must be absolute"):
        settings.LychdSettings(library_sources=[Path("Documents")])
