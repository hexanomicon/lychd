"""Check the worker-probe command when the PostgreSQL address is missing."""

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.integration
def test_worker_probe_requires_postgres(tmp_path: Path) -> None:
    """Report missing PostgreSQL settings before starting the operator command.

    Args:
        tmp_path (Path): Empty directory used in place of the operator's settings.
    """
    env = {
        **{key: value for key, value in os.environ.items() if key.partition("__")[0].upper() != "SERVER"},
        "HOME": str(tmp_path),
        "USERPROFILE": str(tmp_path),
        "APPDATA": str(tmp_path),
        "XDG_CONFIG_HOME": str(tmp_path),
    }
    result = subprocess.run(
        [sys.executable, "-m", "litestar", "--app", "lychd.app:create_app", "worker-probe"],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert "Configure PostgreSQL" in result.stderr
