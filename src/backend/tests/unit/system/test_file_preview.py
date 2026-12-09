"""Verify that Nexus authorizes the opened file before reading from its handle."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest

from lychd.system.file_preview import read_preview


@pytest.mark.unit
def test_verifies_open_descriptor(tmp_path: Path) -> None:
    """Deny a descriptor naming a different file than the one the path checks approved.

    Args:
        tmp_path (Path): Temporary parent holding an approved directory and a separate file.
    """
    root = tmp_path / "source"
    root.mkdir()
    allowed = root / "input"
    allowed.write_bytes(b"input")
    other = tmp_path / "other"
    other.write_bytes(b"private")

    with (
        other.open("rb") as unrelated,
        patch("lychd.system.file_preview.os.open", return_value=os.dup(unrelated.fileno())),
        pytest.raises(PermissionError),
    ):
        read_preview(allowed, {root: root.resolve()})
