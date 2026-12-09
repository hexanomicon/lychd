"""Verify the read_file and write_file guards."""

import pytest

from lychd.domain.sandbox.errors import AccessDeniedError
from tests.conftest import SandboxLayout


@pytest.mark.unit
def test_read_file_in_library(sandbox_layout: SandboxLayout) -> None:
    """Read a read-only library file, capped."""
    result = sandbox_layout.sandbox.read_file(sandbox_layout.library / "notes.txt", max_bytes=5)
    assert (result.text, result.truncated) == ("alpha", True)


@pytest.mark.unit
def test_read_file_outside_is_refused(sandbox_layout: SandboxLayout) -> None:
    """Refuse a file outside the shared folders."""
    with pytest.raises(AccessDeniedError):
        sandbox_layout.sandbox.read_file(sandbox_layout.outside / "secret.txt", max_bytes=100)


@pytest.mark.unit
def test_write_file_creates_parents_in_the_workspace(sandbox_layout: SandboxLayout) -> None:
    """Write a relative path into the workspace, creating its folders."""
    written = sandbox_layout.sandbox.write_file("drafts/plan.md", "# Plan\n")
    assert written == sandbox_layout.policy.workspace / "drafts" / "plan.md"
    assert written.read_text(encoding="utf-8") == "# Plan\n"


@pytest.mark.unit
def test_write_file_in_library_is_refused(sandbox_layout: SandboxLayout) -> None:
    """Refuse a write to a read-only folder and leave the file unchanged."""
    target = sandbox_layout.library / "notes.txt"
    with pytest.raises(AccessDeniedError, match="read-only"):
        sandbox_layout.sandbox.write_file(target, "changed")
    assert target.read_text(encoding="utf-8").startswith("alpha")


@pytest.mark.unit
def test_write_through_symlink_to_outside_is_refused(sandbox_layout: SandboxLayout) -> None:
    """Refuse a write through a Crypt symlink that points to an outside file."""
    link = sandbox_layout.crypt / "link.txt"
    link.symlink_to(sandbox_layout.outside / "secret.txt")
    with pytest.raises(AccessDeniedError):
        sandbox_layout.sandbox.write_file(link, "overwritten")
    assert (sandbox_layout.outside / "secret.txt").read_text(encoding="utf-8") == "secret\n"
