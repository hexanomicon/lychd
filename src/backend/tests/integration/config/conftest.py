"""Provide an isolated Codex for configuration tests."""

from pathlib import Path

import pytest

from lychd.system.constants import PATH_LYCHD_TOML


@pytest.fixture
def settings_file(tmp_path: Path) -> Path:
    """Provide a settings path in a fresh Codex directory.

    Args:
        tmp_path (Path): Temporary root for the configuration directory.

    Returns:
        Path: Location of the settings file in a directory that has yet to be created.
    """
    return tmp_path / "config" / PATH_LYCHD_TOML
