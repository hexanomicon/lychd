"""Verify the active path profile grants only explicit access."""

from pathlib import Path

import pytest

from lychd.domain.sandbox.paths.guard import AccessDeniedError, check_access, resolve_path
from lychd.domain.sandbox.paths.policy import AccessPolicy, AccessRoot


@pytest.mark.unit
def test_default_deny(tmp_path: Path) -> None:
    """Reject requests without an approved root even when the profile has a workspace.

    Args:
        tmp_path (Path): Temporary absolute workspace.
    """
    policy = AccessPolicy(workspace=tmp_path)
    with pytest.raises(AccessDeniedError, match="outside the approved roots"):
        check_access(policy, "draft.md")
    with pytest.raises(AccessDeniedError, match="absolute working directory"):
        check_access(AccessPolicy(), "draft.md")


@pytest.mark.unit
def test_nested_roots_and_explicit_denials(tmp_path: Path) -> None:
    """Apply the innermost matching root and let protected paths override all grants.

    Args:
        tmp_path (Path): Temporary root for the active profile.
    """
    reference = tmp_path / "reference"
    reference.mkdir()
    closed = tmp_path / "closed"
    settings = tmp_path / "settings.toml"
    policy = AccessPolicy(
        roots=(AccessRoot(tmp_path, "rw"), AccessRoot(reference, "ro"), AccessRoot(closed, "rw")),
        workspace=tmp_path,
        protected=(closed,),
        write_protected=(settings,),
    )

    assert check_access(policy, "draft.md", "rw") == tmp_path.resolve() / "draft.md"
    assert check_access(policy, "reference/guide.md") == reference.resolve() / "guide.md"
    assert check_access(policy, settings) == settings.resolve()

    with pytest.raises(AccessDeniedError, match="read-only"):
        check_access(policy, "reference/guide.md", "rw")
    with pytest.raises(AccessDeniedError, match="read-only"):
        check_access(policy, settings, "rw")
    with pytest.raises(AccessDeniedError, match="protected"):
        check_access(policy, closed / "private.md")


@pytest.mark.unit
def test_conflicting_roots_allow_reads_only(tmp_path: Path) -> None:
    """Preserve read-only access when equal roots have conflicting write permissions.

    Args:
        tmp_path (Path): Temporary directory approved in both modes.
    """
    policy = AccessPolicy(roots=(AccessRoot(tmp_path, "ro"), AccessRoot(tmp_path, "rw")))
    target = tmp_path / "draft.md"
    assert check_access(policy, target) == target.resolve()
    with pytest.raises(AccessDeniedError, match="read-only"):
        check_access(policy, target, "rw")


@pytest.mark.unit
def test_spelling_variants_preserve_restrictions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Apply restrictions to canonical spelling aliases where the OS may treat them as equivalent.

    Args:
        tmp_path (Path): Temporary directory approved for writes with narrower restrictions.
        monkeypatch (pytest.MonkeyPatch): Enable conservative matching independently of the test host.
    """
    monkeypatch.setattr("lychd.domain.sandbox.paths.guard._PLATFORM_MAY_ALIAS_NAMES", True)
    reference = tmp_path / "Référence"
    reference.mkdir()
    policy = AccessPolicy(
        roots=(AccessRoot(tmp_path, "rw"), AccessRoot(reference, "ro")),
        workspace=tmp_path,
        protected=(tmp_path / "Private",),
        write_protected=(tmp_path / "Séttings.toml",),
    )

    with pytest.raises(AccessDeniedError, match="read-only"):
        check_access(policy, "RE\u0301FE\u0301RENCE/guide.md", "rw")
    with pytest.raises(AccessDeniedError, match="read-only"):
        check_access(policy, "se\u0301ttings.toml", "rw")
    with pytest.raises(AccessDeniedError, match="protected"):
        check_access(policy, "PRIVATE/notes.md")


@pytest.mark.unit
def test_missing_root_approves_only_one_path(tmp_path: Path) -> None:
    """Keep a grant for a new file from applying to the contents of a directory created later.

    Args:
        tmp_path (Path): Temporary parent of the prospective file.
    """
    target = tmp_path / "draft.md"
    policy = AccessPolicy(roots=(AccessRoot(target, "rw"),))
    assert check_access(policy, target, "rw") == target.resolve()

    target.mkdir()
    with pytest.raises(AccessDeniedError, match="outside the approved roots"):
        check_access(policy, target / "notes.md")


@pytest.mark.unit
def test_literal_home_argument(tmp_path: Path) -> None:
    """Keep a leading tilde literal in a command argument handled without a shell.

    Args:
        tmp_path (Path): Working directory used to resolve the literal argument.
    """
    assert resolve_path("~/draft.md", tmp_path, expand_user=False) == tmp_path.resolve() / "~" / "draft.md"
