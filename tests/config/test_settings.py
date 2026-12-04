"""Verify how application settings combine TOML with environment overrides."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest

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
