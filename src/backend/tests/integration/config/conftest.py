"""Isolate the settings file and its environment overrides for configuration tests."""

import os
from pathlib import Path

import pytest

from lychd.config import settings
from lychd.system.constants import PATH_LYCHD_TOML


@pytest.fixture
def settings_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Redirect settings to a fresh path and clear inherited LychD overrides.

    Args:
        tmp_path (Path): Temporary root for the configuration directory.
        monkeypatch (pytest.MonkeyPatch): Restores the path lookup and environment after the test.

    Returns:
        Path: Location of the settings file in a directory that has yet to be created.
    """
    for key in tuple(os.environ):
        if key.partition("__")[0].lower() in settings.Settings.model_fields:
            monkeypatch.delenv(key)
    path = tmp_path / "config" / PATH_LYCHD_TOML
    monkeypatch.setattr(settings, "get_config_path", lambda: path)
    return path
