"""Shared fixtures: a fake LychD folder layout and a sandbox built on it."""

from dataclasses import dataclass
from pathlib import Path

import pytest

from lychd.config.settings import ExecutionSettings, LychdSettings, Settings
from lychd.domain.sandbox.schemas import AccessPolicy
from lychd.domain.sandbox.service import Sandbox
from lychd.system.paths import SystemPaths


@dataclass(frozen=True)
class SandboxLayout:
    """Folders under a temporary directory, and the sandbox built from them."""

    paths: SystemPaths
    models: Path
    library: Path
    work: Path
    outside: Path
    settings: Settings
    sandbox: Sandbox

    @property
    def crypt(self) -> Path:
        """Return the read-write LychD data folder."""
        return self.paths.data

    @property
    def policy(self) -> AccessPolicy:
        """Return the sandbox's folder policy."""
        return self.sandbox.policy


@pytest.fixture
def sandbox_layout(tmp_path: Path) -> SandboxLayout:
    """Create Codex, Crypt, cache, models, a library, a work folder and an outside folder.

    Args:
        tmp_path: Temporary directory for this test.

    Returns:
        The layout with a sandbox that shares `library` read-only and `work` read-write.
    """
    root = tmp_path.resolve()
    paths = SystemPaths(config=root / "config", data=root / "crypt", cache=root / "cache")
    models, library, work, outside = (root / name for name in ("models", "library", "work", "outside"))
    for folder in (*paths, models, library, work, outside):
        folder.mkdir()
    (library / "notes.txt").write_text("alpha\nbeta\nalpha\n", encoding="utf-8")
    (outside / "secret.txt").write_text("secret\n", encoding="utf-8")

    settings = Settings.model_construct(
        lychd=LychdSettings(models_dir=models, library_sources=[library], work_sources=[work]),
        execution=ExecutionSettings(),
    )
    return SandboxLayout(paths, models, library, work, outside, settings, Sandbox.from_settings(settings, paths))
