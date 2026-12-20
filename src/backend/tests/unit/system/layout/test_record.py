"""Verify the install record: round trip, owner-only mode, and refusal to overwrite a damaged record."""

import stat
import sys
from pathlib import Path

import pytest

from lychd.system.layout.record import RecordError, add_to_record, read_record
from lychd.system.layout.schemas import DeleteScope, RecordEntry, Storage


@pytest.mark.unit
def test_record_round_trip_and_mode(tmp_path: Path) -> None:
    """Entries survive a write and read, later entries replace earlier ones, and only the owner can read the file.

    Args:
        tmp_path (Path): Temporary folder holding the record.
    """
    record = tmp_path / "config" / ".lychd-install.toml"
    odd = tmp_path / 'my "odd" \\ folder ✓'
    first = RecordEntry(odd, Storage.SIMPLE_DIRECTORY, DeleteScope.LAB, 1, 2)
    second = RecordEntry(tmp_path / "db", Storage.SNAPSHOT_VOLUME, DeleteScope.DATABASE, 3, 2**40)

    add_to_record(record, [first])
    add_to_record(record, [second, RecordEntry(odd, Storage.SIMPLE_DIRECTORY, DeleteScope.LAB, 1, 9)])

    assert read_record(record) == (RecordEntry(odd, Storage.SIMPLE_DIRECTORY, DeleteScope.LAB, 1, 9), second)
    if sys.platform != "win32":
        assert stat.S_IMODE(record.stat().st_mode) == 0o600


@pytest.mark.unit
@pytest.mark.parametrize(
    "text", ["not = [toml", '[[entries]]\npath = "/x"\n', '[[entries]]\npath = "/x"\nstorage = "nope"\n']
)
def test_damaged_record_is_refused_and_kept(tmp_path: Path, text: str) -> None:
    """A damaged record raises and is never overwritten, so no ownership evidence is lost.

    Args:
        tmp_path (Path): Temporary folder holding the record.
        text (str): Damaged record contents.
    """
    record = tmp_path / ".lychd-install.toml"
    record.write_text(text, encoding="utf-8")

    with pytest.raises(RecordError, match="damaged"):
        add_to_record(record, [RecordEntry(tmp_path / "lab", Storage.SIMPLE_DIRECTORY, DeleteScope.LAB, 1, 2)])
    assert record.read_text(encoding="utf-8") == text
