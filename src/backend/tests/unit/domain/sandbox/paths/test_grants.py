"""Verify that grant edits produce isolated settings candidates."""

from pathlib import Path

import pytest

from lychd.config.settings import LychdSettings
from lychd.domain.sandbox.paths.grants import share_path, unshare_path
from lychd.domain.sandbox.paths.guard import AccessDeniedError
from lychd.domain.sandbox.paths.policy import AccessPolicy, AccessRoot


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
    original = LychdSettings(library_sources=[source, unrelated], alliances=[["sample"]])
    policy = AccessPolicy()

    candidate = share_path(original, "~/source", "rw", policy=policy)

    assert candidate.library_sources == [unrelated]
    assert candidate.work_sources == [source.resolve()]
    assert candidate.alliances == original.alliances
    assert original.library_sources == [source, unrelated]
    assert original.work_sources == []
    assert share_path(candidate, source, "rw", policy=policy) == candidate


@pytest.mark.unit
def test_share_accepts_a_single_file(tmp_path: Path) -> None:
    """Grant one file without its directory.

    Args:
        tmp_path (Path): Temporary directory containing the file.
    """
    file = tmp_path / "plain.txt"
    file.touch()
    assert share_path(LychdSettings(), file, "ro", policy=AccessPolicy()).library_sources == [file.resolve()]


@pytest.mark.unit
def test_share_names_the_reason_for_a_refusal(tmp_path: Path) -> None:
    """Refuse paths that do not exist, that LychD keeps for itself, or that cover a protected directory.

    Args:
        tmp_path (Path): Temporary share parent containing a protected directory and one that LychD opens itself.
    """
    protected = tmp_path / "private"
    child = protected / "child"
    child.mkdir(parents=True)
    own = tmp_path / "lab"
    (own / "draft").mkdir(parents=True)
    settings = LychdSettings()
    policy = AccessPolicy(roots=(AccessRoot(own, "rw"),), protected=(protected,))

    for raw in ("relative", "~nobody-has-this-name/x"):
        with pytest.raises(ValueError, match="begins with ~"):
            share_path(settings, raw, "ro", policy=policy)
    with pytest.raises(ValueError, match="no file or folder"):
        share_path(settings, tmp_path / "missing", "ro", policy=policy)
    with pytest.raises(AccessDeniedError, match="whole disk"):
        share_path(settings, tmp_path.anchor, "ro", policy=policy)
    with pytest.raises(AccessDeniedError, match="sets the access"):
        share_path(settings, own, "ro", policy=policy)
    for path in (protected, child):
        with pytest.raises(AccessDeniedError, match=r"LychD keeps .*private closed"):
            share_path(settings, path, "ro", policy=policy)
    with pytest.raises(AccessDeniedError, match=r"contains .*private, which LychD keeps closed"):
        share_path(settings, tmp_path, "ro", policy=policy)
    assert share_path(settings, own / "draft", "ro", policy=policy).library_sources == [(own / "draft").resolve()]


@pytest.mark.unit
def test_share_respects_write_protection(tmp_path: Path) -> None:
    """Permit a read grant over write-protected content and reject a write grant.

    Args:
        tmp_path (Path): Candidate directory containing a protected settings path.
    """
    policy = AccessPolicy(write_protected=(tmp_path / "settings.toml",))
    settings = LychdSettings()

    assert share_path(settings, tmp_path, "ro", policy=policy).library_sources == [tmp_path.resolve()]
    with pytest.raises(AccessDeniedError, match="keeps read-only"):
        share_path(settings, tmp_path, "rw", policy=policy)


@pytest.mark.unit
def test_unshare_leaves_parent_child_and_unrelated_rules(tmp_path: Path) -> None:
    """Remove a missing explicit root while preserving independent parent and child grants.

    Args:
        tmp_path (Path): Temporary parent root containing an absent configured child.
    """
    source = tmp_path / "absent"
    child = source / "nested"
    original = LychdSettings(library_sources=[source, child], work_sources=[tmp_path])

    candidate = unshare_path(original, source)

    assert candidate.library_sources == [child]
    assert candidate.work_sources == [tmp_path]
    assert original.library_sources == [source, child]
    assert unshare_path(candidate, source) == candidate
