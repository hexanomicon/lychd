"""Check generated Quadlets with Podman's own generator, when it is installed."""

import os
import subprocess
from pathlib import Path

import pytest

from lychd.config.codex import Codex
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.settings import SettingsDocument
from lychd.system.containers.deployment import build_deployment
from lychd.system.containers.output import replace_directory
from lychd.system.containers.quadlet import QuadletWriter
from lychd.system.paths import SystemPaths

GENERATORS = [Path("/usr/lib/podman/quadlet"), Path("/usr/libexec/podman/quadlet")]
GENERATOR = next((path for path in GENERATORS if path.is_file()), None)


@pytest.mark.integration
@pytest.mark.skipif(GENERATOR is None, reason="Podman's Quadlet generator is not installed")
def test_podman_accepts_every_generated_file(tmp_path: Path) -> None:
    """Generate a service for every file and pass arguments through to podman run literally.

    Args:
        tmp_path (Path): Holds the generated files.
    """
    assert GENERATOR is not None
    settings = SettingsDocument.model_validate({})
    rune = SoulstoneConfig(
        name="qwen", image="example.org/llama@sha256:1", port=8100, args=["-m", "/m/a b", "$HOME", "5%"]
    )
    deployment = build_deployment(
        Codex(settings, {"runes/animators/soulstones/qwen.toml": rune}),
        SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache"),
    )
    output = tmp_path / "quadlet"
    replace_directory(output, QuadletWriter().render(deployment), tmp_path)

    result = subprocess.run(  # noqa: S603 - fixed generator path with a dry-run flag
        [str(GENERATOR), "-dryrun", "-user"],
        env={**os.environ, "QUADLET_UNIT_DIRS": str(output)},
        capture_output=True,
        text=True,
        check=True,
    )

    units = {
        "lychd-network",
        "lychd-provision",
        "lychd-postgres",
        "lychd-migrate",
        "lychd-vessel",
        "lychd-soulstone-qwen",
    }
    assert {
        line.strip("-").removesuffix(".service") for line in result.stdout.splitlines() if line.startswith("---")
    } == units
    assert '-m "/m/a\\x20b" $$HOME 5%%' in result.stdout
    assert "-v %h/models:/models:ro" in result.stdout
    assert "--userns keep-id:uid=999,gid=999" in result.stdout
    # The provisioning job reads all three. The migration and Vessel each read one of them again.
    for secret, uses in (("lychd_db_password", 1), ("lychd_db_owner_password", 2), ("lychd_db_runtime_password", 2)):
        assert result.stdout.count(f"--secret {secret},type=mount") == uses
    assert "docker-ensure-initdb.sh" in result.stdout
    assert "Type=oneshot" in result.stdout
    assert "--sdnotify=healthy" in result.stdout
    assert "--pull never" in result.stdout
    assert "Requires=lychd-postgres.service" in result.stdout
    assert "After=lychd-postgres.service" in result.stdout
