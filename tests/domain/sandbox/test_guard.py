"""Verify which folders the agent may read and write."""

from pathlib import Path

import pytest

from lychd.config.settings import LychdSettings, Settings
from lychd.domain.sandbox.errors import AccessDeniedError
from lychd.domain.sandbox.guard import check_access
from lychd.domain.sandbox.policy import build_policy
from lychd.system.paths import SystemPaths
from tests.conftest import SandboxLayout


@pytest.mark.unit
def test_settings_stay_read_only_when_codex_and_crypt_share_a_folder(tmp_path: Path) -> None:
    """On macOS Codex and Crypt are one folder: keep lychd.toml and runes/ read-only, the rest writable."""
    support = tmp_path.resolve() / "Application Support" / "lychd"
    support.mkdir(parents=True)
    paths = SystemPaths(config=support, data=support, cache=tmp_path / "cache")
    policy = build_policy(Settings.model_construct(lychd=LychdSettings(models_dir=tmp_path / "models")), paths)

    check_access(policy, support / "lab" / "notes.md", "write", support)
    check_access(policy, support / "lychd.toml", "read", support)
    for locked in ("lychd.toml", "runes/animator/x.toml"):
        with pytest.raises(AccessDeniedError, match="settings are read-only"):
            check_access(policy, support / locked, "write", support)


@pytest.mark.unit
def test_innermost_shared_folder_decides_writes(tmp_path: Path) -> None:
    """Keep a read-only library read-only even when it sits inside a read-write folder."""
    root = tmp_path.resolve()
    work, library = root / "work", root / "work" / "library"
    library.mkdir(parents=True)
    paths = SystemPaths(config=root / "config", data=root / "crypt", cache=root / "cache")
    lychd = LychdSettings(models_dir=root / "models", library_sources=[library], work_sources=[work])
    policy = build_policy(Settings.model_construct(lychd=lychd), paths)

    check_access(policy, work / "draft.md", "write", work)
    with pytest.raises(AccessDeniedError, match="read-only"):
        check_access(policy, library / "book.pdf", "write", work)


@pytest.mark.unit
def test_policy_lists_lychd_folders_and_configured_sources(sandbox_layout: SandboxLayout) -> None:
    """Share Crypt and work_sources read-write; Codex, cache, models and library_sources read-only."""
    policy = sandbox_layout.policy
    assert [(root.source, root.resolved) for root in policy.read_write] == [
        ("crypt", sandbox_layout.crypt),
        ("work_sources", sandbox_layout.work),
    ]
    assert [root.source for root in policy.read_only] == ["codex", "cache", "models", "library_sources"]
    assert policy.workspace == sandbox_layout.crypt / "lab"


@pytest.mark.unit
def test_read_is_allowed_in_read_only_and_read_write_folders(sandbox_layout: SandboxLayout) -> None:
    """Read a library file and a Crypt file."""
    policy, cwd = sandbox_layout.policy, sandbox_layout.crypt
    assert (
        check_access(policy, sandbox_layout.library / "notes.txt", "read", cwd) == sandbox_layout.library / "notes.txt"
    )
    assert check_access(policy, "file.txt", "read", cwd) == sandbox_layout.crypt / "file.txt"


@pytest.mark.unit
def test_write_is_allowed_only_in_read_write_folders(sandbox_layout: SandboxLayout) -> None:
    """Write in Crypt and work_sources; refuse the library as read-only."""
    policy, cwd = sandbox_layout.policy, sandbox_layout.crypt
    check_access(policy, sandbox_layout.crypt / "new.txt", "write", cwd)
    check_access(policy, sandbox_layout.work / "new.txt", "write", cwd)
    with pytest.raises(AccessDeniedError, match="read-only"):
        check_access(policy, sandbox_layout.library / "notes.txt", "write", cwd)


@pytest.mark.unit
@pytest.mark.parametrize("raw", ["../outside/secret.txt", "../crypt/../outside/secret.txt", "/etc/passwd"])
def test_paths_outside_shared_folders_are_refused(sandbox_layout: SandboxLayout, raw: str) -> None:
    """Refuse absolute paths and `..` escapes outside every shared folder."""
    with pytest.raises(AccessDeniedError, match="outside the folders"):
        check_access(sandbox_layout.policy, raw, "read", sandbox_layout.crypt)


@pytest.mark.unit
def test_symlink_pointing_outside_is_refused(sandbox_layout: SandboxLayout) -> None:
    """Follow a symlink inside Crypt to its target outside, and refuse it."""
    link = sandbox_layout.crypt / "escape"
    link.symlink_to(sandbox_layout.outside)
    with pytest.raises(AccessDeniedError):
        check_access(sandbox_layout.policy, "escape/secret.txt", "read", sandbox_layout.crypt)


@pytest.mark.unit
@pytest.mark.parametrize("name", ["postgres", "extensions"])
def test_protected_crypt_folders_are_closed(sandbox_layout: SandboxLayout, name: str) -> None:
    """Refuse reads and writes in Crypt folders that hold the database and extensions."""
    with pytest.raises(AccessDeniedError, match="closed"):
        check_access(sandbox_layout.policy, f"{name}/data", "read", sandbox_layout.crypt)


@pytest.mark.unit
def test_tilde_is_literal_for_command_arguments(sandbox_layout: SandboxLayout) -> None:
    """Check `~/x` as a folder named `~` under the working folder, as a program without a shell sees it."""
    checked = check_access(sandbox_layout.policy, "~/x", "write", sandbox_layout.crypt, expand_user=False)
    assert checked == sandbox_layout.crypt / "~" / "x"
