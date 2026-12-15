"""Verify that grant edits produce isolated settings candidates."""

from pathlib import Path

import pytest

from lychd.config.components.sandbox import MountSettings
from lychd.domain.sandbox.paths.grants import share_path, unshare_path
from lychd.domain.sandbox.paths.guard import AccessDeniedError
from lychd.domain.sandbox.paths.policy import AccessPolicy


@pytest.mark.unit
def test_share_directory_changes_only_the_explicit_grant(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Move an approved directory to a new access mode in a separate candidate.

    Args:
        tmp_path (Path): Temporary operator home with an existing directory.
        monkeypatch (pytest.MonkeyPatch): Isolates tilde expansion from the operator's real home.
    """
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    source = tmp_path / "source"
    source.mkdir()
    unrelated = tmp_path / "library"
    original = MountSettings(library_sources=[source, unrelated], models_dir=tmp_path / "models")
    policy = AccessPolicy()

    candidate = share_path(original, "~/source", "rw", policy=policy)

    assert candidate.library_sources == [unrelated]
    assert candidate.work_sources == [source.resolve()]
    assert candidate.models_dir == original.models_dir
    assert original.library_sources == [source, unrelated]
    assert original.work_sources == []
    assert share_path(candidate, source, "rw", policy=policy) == candidate


@pytest.mark.unit
def test_share_rejects_non_directories_and_broad_grants(tmp_path: Path) -> None:
    """Validate existence and refuse grants that cover protected directories.

    Args:
        tmp_path (Path): Temporary share parent containing a protected directory and a regular file.
    """
    protected = tmp_path / "private"
    protected.mkdir()
    child = protected / "child"
    child.mkdir()
    file = tmp_path / "plain.txt"
    file.touch()
    settings = MountSettings()
    policy = AccessPolicy(protected=(protected,))

    with pytest.raises(AccessDeniedError, match="absolute working directory"):
        share_path(settings, "relative", "ro", policy=policy)
    for path in (file, tmp_path / "missing"):
        with pytest.raises(ValueError, match="existing directory"):
            share_path(settings, path, "ro", policy=policy)
    with pytest.raises(AccessDeniedError, match="filesystem root"):
        share_path(settings, tmp_path.anchor, "ro", policy=policy)
    for path in (tmp_path, protected, child):
        with pytest.raises(AccessDeniedError, match="protected path"):
            share_path(settings, path, "ro", policy=policy)


@pytest.mark.unit
def test_share_respects_write_protection(tmp_path: Path) -> None:
    """Permit a read grant over write-protected content and reject a write grant.

    Args:
        tmp_path (Path): Candidate directory containing a protected settings path.
    """
    policy = AccessPolicy(write_protected=(tmp_path / "settings.toml",))
    settings = MountSettings()

    assert share_path(settings, tmp_path, "ro", policy=policy).library_sources == [tmp_path.resolve()]
    with pytest.raises(AccessDeniedError, match="protected path"):
        share_path(settings, tmp_path, "rw", policy=policy)


@pytest.mark.unit
def test_unshare_leaves_parent_child_and_unrelated_rules(tmp_path: Path) -> None:
    """Remove a missing explicit root while preserving independent parent and child grants.

    Args:
        tmp_path (Path): Temporary parent root containing an absent configured child.
    """
    source = tmp_path / "absent"
    child = source / "nested"
    original = MountSettings(library_sources=[source, child], work_sources=[tmp_path])

    candidate = unshare_path(original, source)

    assert candidate.library_sources == [child]
    assert candidate.work_sources == [tmp_path]
    assert original.library_sources == [source, child]
    assert unshare_path(candidate, source) == candidate
