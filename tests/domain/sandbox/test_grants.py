"""Verify sharing and unsharing paths, and that grants reach the sandbox."""

from pathlib import Path

import pytest

from lychd.config import settings
from lychd.domain.sandbox.errors import AccessDeniedError, GrantOverriddenError, GrantRefusedError
from lychd.domain.sandbox.grants import grant, revoke
from lychd.domain.sandbox.schemas import AccessMode
from lychd.domain.sandbox.service import Sandbox
from tests.conftest import SandboxLayout


@pytest.fixture
def config_file(sandbox_layout: SandboxLayout, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Use a temporary lychd.toml, with no environment overrides for the shared folders.

    Args:
        sandbox_layout: The temporary folders.
        monkeypatch: Fixture for pointing the settings loader at the file.

    Returns:
        The settings file inside the temporary Codex folder.
    """
    path = sandbox_layout.paths.config / "lychd.toml"
    monkeypatch.setattr(settings, "get_config_path", lambda: path)
    for variable in ("LYCHD__LIBRARY_SOURCES", "LYCHD__WORK_SOURCES"):
        monkeypatch.delenv(variable, raising=False)
    return path


def _reloaded(layout: SandboxLayout) -> Sandbox:
    """Build the sandbox again from the temporary lychd.toml, as the next request would.

    Args:
        layout: The temporary folders.

    Returns:
        A sandbox reflecting the saved grants.
    """
    return Sandbox.from_settings(settings.get_settings(), layout.paths)


@pytest.mark.integration
def test_granted_folder_becomes_readable_and_revoking_closes_it(
    sandbox_layout: SandboxLayout, config_file: Path
) -> None:
    """Share an outside folder read-only, read a file in it, then unshare it."""
    secret = sandbox_layout.outside / "secret.txt"
    with pytest.raises(AccessDeniedError):
        _reloaded(sandbox_layout).read_file(secret)

    grant(config_file, sandbox_layout.policy, str(sandbox_layout.outside), "ro")
    shared = _reloaded(sandbox_layout)
    assert shared.read_file(secret).text == "secret\n"
    with pytest.raises(AccessDeniedError, match="read-only"):
        shared.write_file(secret, "changed")

    assert revoke(config_file, str(sandbox_layout.outside)) is True
    with pytest.raises(AccessDeniedError):
        _reloaded(sandbox_layout).read_file(secret)


@pytest.mark.integration
def test_single_file_grant_does_not_open_its_folder(sandbox_layout: SandboxLayout, config_file: Path) -> None:
    """Share one file: it is readable, its neighbour is not."""
    neighbour = sandbox_layout.outside / "other.txt"
    neighbour.write_text("other\n", encoding="utf-8")

    grant(config_file, sandbox_layout.policy, str(sandbox_layout.outside / "secret.txt"), "ro")
    shared = _reloaded(sandbox_layout)

    assert shared.read_file(sandbox_layout.outside / "secret.txt").text == "secret\n"
    with pytest.raises(AccessDeniedError):
        shared.read_file(neighbour)
    assert [root.kind for root in shared.policy.read_only if root.source == "library_sources"] == ["file"]


@pytest.mark.integration
def test_read_write_grant_allows_writes(sandbox_layout: SandboxLayout, config_file: Path) -> None:
    """Share an outside folder read-write and write a file into it."""
    grant(config_file, sandbox_layout.policy, str(sandbox_layout.outside), "rw")

    written = _reloaded(sandbox_layout).write_file(sandbox_layout.outside / "new.txt", "hello")

    assert written.read_text(encoding="utf-8") == "hello"


@pytest.mark.unit
@pytest.mark.parametrize(
    ("raw", "mode", "reason"),
    [
        ("relative/folder", "ro", "absolute path"),
        ("", "ro", "absolute path"),
        ("{outside}/missing", "ro", "nothing exists"),
        ("/", "ro", "whole disk"),
        ("{crypt}/postgres", "ro", "closed"),
        ("{config}/lychd.toml", "rw", "settings stay read-only"),
    ],
)
def test_refused_grants(
    sandbox_layout: SandboxLayout, config_file: Path, raw: str, mode: AccessMode, reason: str
) -> None:
    """Refuse paths that are relative, missing, the whole disk, closed, or LychD's settings."""
    (sandbox_layout.crypt / "postgres").mkdir()
    config_file.write_text("", encoding="utf-8")
    folders = {"outside": sandbox_layout.outside, "crypt": sandbox_layout.crypt, "config": sandbox_layout.paths.config}

    with pytest.raises(GrantRefusedError, match=reason):
        grant(config_file, sandbox_layout.policy, raw.format(**folders), mode)


@pytest.mark.unit
def test_environment_override_is_reported(
    sandbox_layout: SandboxLayout, config_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Refuse an edit that LYCHD__LIBRARY_SOURCES would hide, without touching lychd.toml."""
    monkeypatch.setenv("LYCHD__LIBRARY_SOURCES", "[]")

    with pytest.raises(GrantOverriddenError, match="LYCHD__LIBRARY_SOURCES"):
        grant(config_file, sandbox_layout.policy, str(sandbox_layout.outside), "ro")
    assert not config_file.exists()


@pytest.mark.unit
def test_lychd_folders_cannot_be_revoked(sandbox_layout: SandboxLayout, config_file: Path) -> None:
    """Report False for a path that was never added, such as Crypt."""
    assert revoke(config_file, str(sandbox_layout.crypt)) is False
