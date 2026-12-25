"""Read the mounted secrets from inside real containers, as the user that bind maps into each one.

The ordinary test run leaves this file out, because it needs rootless Podman and downloads a small image.
"""

import os
import shutil
import subprocess
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest

from lychd.config.codex import Codex
from lychd.config.settings import SettingsDocument
from lychd.system.containers.deployment import build_deployment
from lychd.system.containers.quadlet import QuadletWriter
from lychd.system.paths import SystemPaths

PODMAN = shutil.which("podman")
IMAGE = "docker.io/library/busybox:1.37"
# Podman refuses keep-id for root, and bind refuses to run as root.
ROOTLESS = hasattr(os, "geteuid") and os.geteuid() != 0
SCRIPT = 'id -u; for file in /run/secrets/*; do [ -e "$file" ] && echo "${file##*/}=$(cat "$file")"; done; true'


def _podman(*arguments: str, stdin: str | None = None) -> str:
    """Run one Podman command.

    Args:
        *arguments (str): Command and its options.
        stdin (str | None): Text to send, or None for no input.

    Returns:
        str: Standard output.
    """
    assert PODMAN is not None
    return subprocess.run(  # noqa: S603 - fixed program with values from this test
        [PODMAN, *arguments], input=stdin, capture_output=True, text=True, check=True
    ).stdout


@pytest.fixture
def stored() -> Iterator[dict[str, str]]:
    """Create one throwaway secret for each name that bind uses, without touching the operator's own.

    Yields:
        dict[str, str]: Podman name of the throwaway secret, keyed by the name bind uses.
    """
    names = ("lychd_db_password", "lychd_db_owner_password", "lychd_db_runtime_password", "lychd_app_secret_key")
    created: dict[str, str] = {}
    try:
        for name in names:
            alias = f"lychd-test-{uuid4().hex}"
            _podman("secret", "create", alias, "-", stdin=f"value of {name}")
            created[name] = alias
        yield created
    finally:
        if created:
            _podman("secret", "rm", *created.values())


@pytest.mark.container
@pytest.mark.skipif(PODMAN is None or not ROOTLESS, reason="needs rootless Podman")
@pytest.mark.parametrize(
    ("service", "expected"),
    [
        ("lychd-provision", ["lychd_db_owner_password", "lychd_db_password", "lychd_db_runtime_password"]),
        ("lychd-postgres", []),
        ("lychd-migrate", ["lychd_db_owner_password"]),
        ("lychd-vessel", ["lychd_app_secret_key", "lychd_db_runtime_password"]),
    ],
)
def test_container_user_reads_only_its_own_secrets(service: str, expected: list[str], stored: dict[str, str]) -> None:
    """Start a stand-in image with the user mapping and secrets from the generated file.

    Args:
        service (str): Service ID.
        expected (list[str]): Secrets that the container must read, in name order. No other may appear.
        stored (dict[str, str]): Throwaway secrets.
    """
    paths = SystemPaths(Path("/config"), Path("/data"), Path("/cache"))
    files = QuadletWriter().render(build_deployment(Codex(SettingsDocument(), {}), paths))
    keys = [line.partition("=")[::2] for line in files[f"{service}.container"].splitlines()]
    options = [f"--userns={value}" for key, value in keys if key == "UserNS"]
    for key, value in keys:
        if key == "Secret":
            name, _, delivery = value.partition(",")
            options.append(f"--secret={stored[name]},{delivery},target={name}")

    uid, *secrets = _podman("run", "--rm", *options, IMAGE, "sh", "-c", SCRIPT).splitlines()

    assert uid != "0"
    assert secrets == [f"{name}=value of {name}" for name in expected]
