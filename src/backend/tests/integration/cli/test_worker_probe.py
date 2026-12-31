"""Check the operator's worker-probe command when PostgreSQL is disabled."""

import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.integration
def test_worker_probe_requires_postgres(tmp_path: Path) -> None:
    """Run the operator command in the memory profile and check its exit status.

    Args:
        tmp_path (Path): Empty directory used in place of the operator's settings.
    """
    env = {
        **os.environ,
        "HOME": str(tmp_path),
        "USERPROFILE": str(tmp_path),
        "WIN_PD_OVERRIDE_APPDATA": str(tmp_path),
        "XDG_CONFIG_HOME": str(tmp_path),
        "SERVER__DATABASE__PROFILE": "memory",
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
    assert "Configure PostgreSQL to use the worker probe." in result.stderr
