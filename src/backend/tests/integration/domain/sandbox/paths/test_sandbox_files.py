"""Exercise approved text I/O through the host descriptor adapter."""

import os
from pathlib import Path

import pytest

from lychd.domain.sandbox.paths.files import FileText, read_file, write_file
from lychd.domain.sandbox.paths.guard import AccessDeniedError
from lychd.domain.sandbox.paths.policy import AccessPolicy, AccessRoot

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(os.open not in os.supports_dir_fd, reason="Host lacks descriptor-relative opens"),
]


def test_read_write_and_replace(tmp_path: Path) -> None:
    """Create, read and replace a UTF-8 file through an explicitly writable profile.

    Args:
        tmp_path (Path): Existing writable directory for the file.
    """
    policy = AccessPolicy(roots=(AccessRoot(tmp_path, "rw"),), workspace=tmp_path)
    target = tmp_path.resolve() / "notes.md"

    assert write_file(policy, "notes.md", "éclair") == target
    assert read_file(policy, "notes.md", max_bytes=2) == FileText(target, "é", truncated=True)
    assert read_file(policy, "notes.md", max_bytes=0) == FileText(target, "", truncated=True)

    assert write_file(policy, "notes.md", "更新") == target
    assert read_file(policy, "notes.md", max_bytes=1024) == FileText(target, "更新", truncated=False)
    assert tuple(tmp_path.iterdir()) == (target,)


def test_write_requires_an_existing_writable_parent(tmp_path: Path) -> None:
    """Leave unrelated filesystem state unchanged when a write cannot proceed.

    Args:
        tmp_path (Path): Temporary parent for both approved profiles.
    """
    target = tmp_path / "notes.md"
    target.write_text("original", encoding="utf-8")
    readonly = AccessPolicy(roots=(AccessRoot(tmp_path, "ro"),), workspace=tmp_path)
    writable = AccessPolicy(roots=(AccessRoot(tmp_path, "rw"),), workspace=tmp_path)

    with pytest.raises(AccessDeniedError, match="read-only"):
        write_file(readonly, target, "new")
    with pytest.raises(FileNotFoundError):
        write_file(writable, "missing/notes.md", "new")

    assert target.read_text(encoding="utf-8") == "original"
    assert not (tmp_path / "missing").exists()
