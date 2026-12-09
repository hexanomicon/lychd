"""Check the app factory's import boundary."""

import subprocess
import sys
from pathlib import Path

import pytest

from lychd import app


@pytest.mark.unit
def test_factory_import_without_server_dependencies() -> None:
    """Import the ASGI entry point with site packages and environment overrides disabled."""
    subprocess.run(
        [sys.executable, "-ESB", "-c", "from lychd.app import create_app"],
        cwd=Path(app.__file__).resolve().parents[1],
        check=True,
    )
