"""Verify the shared layout path constants stay relative and derive from their parents."""

from pathlib import Path

import pytest

from lychd.system import constants
from lychd.system.constants import (
    PATH_ANIMATORS_DIR,
    PATH_PORTALS_DIR,
    PATH_POSTGRES_DATA_DIR,
    PATH_POSTGRES_DIR,
    PATH_POSTGRES_SNAPSHOTS_DIR,
    PATH_RUNES_DIR,
    PATH_SOULSTONES_DIR,
)


@pytest.mark.unit
def test_constants_are_relative() -> None:
    """Every `PATH_*` constant is a relative path so it can join any resolved root."""
    paths = {name: value for name, value in vars(constants).items() if name.startswith("PATH_")}
    assert paths
    for name, value in paths.items():
        assert isinstance(value, Path), name
        assert not value.is_absolute(), name


@pytest.mark.unit
@pytest.mark.parametrize(
    ("child", "parent", "name"),
    [
        (PATH_ANIMATORS_DIR, PATH_RUNES_DIR, "animators"),
        (PATH_SOULSTONES_DIR, PATH_ANIMATORS_DIR, "soulstones"),
        (PATH_PORTALS_DIR, PATH_ANIMATORS_DIR, "portals"),
        (PATH_POSTGRES_DATA_DIR, PATH_POSTGRES_DIR, "data"),
        (PATH_POSTGRES_SNAPSHOTS_DIR, PATH_POSTGRES_DIR, "snapshots"),
    ],
)
def test_child_extends_parent(child: Path, parent: Path, name: str) -> None:
    """Each child path equals its parent joined with one name.

    Args:
        child (Path): Derived constant under test.
        parent (Path): Constant the child must extend.
        name (str): Single path segment expected between them.
    """
    assert child == parent / name
