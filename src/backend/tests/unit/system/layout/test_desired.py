"""Verify the desired layout for each platform's roots without touching disk."""

from pathlib import Path

import pytest

from lychd.system.layout import DeleteScope, LayoutService, PathSpec, Storage
from lychd.system.layout.filesystems import GenericFilesystem
from lychd.system.paths import SystemPaths

HOME = Path("/home/user")
SUPPORT = Path("/Users/user/Library/Application Support/lychd")
ROAMING = Path("C:/Users/user/AppData/Roaming/lychd")
LOCAL = Path("C:/Users/user/AppData/Local/lychd")

LINUX = SystemPaths(HOME / ".config/lychd", HOME / ".local/share/lychd", HOME / ".cache/lychd")
MACOS = SystemPaths(SUPPORT, SUPPORT, Path("/Users/user/Library/Caches/lychd"))
WINDOWS = SystemPaths(ROAMING, LOCAL, LOCAL / "Cache")
PLATFORMS = pytest.mark.parametrize("paths", [LINUX, MACOS, WINDOWS], ids=["linux", "macos", "windows"])


def _by_path(paths: SystemPaths) -> dict[Path, PathSpec]:
    """Index the desired layout by path.

    Args:
        paths (SystemPaths): Roots to build the layout for.

    Returns:
        dict[Path, PathSpec]: Each desired spec keyed by its path.
    """
    return {spec.path: spec for spec in LayoutService(GenericFilesystem(), paths).desired()}


@pytest.mark.unit
@PLATFORMS
def test_scopes_and_storage(paths: SystemPaths) -> None:
    """Every FR1 folder sits under its root with the right scope and storage.

    Args:
        paths (SystemPaths): Roots of one platform.
    """
    config, data, cache = paths
    expected = {
        config / "runes": DeleteScope.CONFIG,
        config / "runes/animators": DeleteScope.CONFIG,
        config / "runes/animators/soulstones": DeleteScope.CONFIG,
        config / "runes/animators/portals": DeleteScope.CONFIG,
        data / "core": DeleteScope.CORE,
        data / "compositions": DeleteScope.COMPOSITIONS,
        data / "lab": DeleteScope.LAB,
        data / "postgres/data": DeleteScope.DATABASE,
        data / "postgres/snapshots": DeleteScope.SNAPSHOTS,
        cache: DeleteScope.CACHE,
    }
    specs = _by_path(paths)
    assert {path: spec.scope for path, spec in specs.items()} == expected
    snapshot_volumes = [path for path, spec in specs.items() if spec.storage is Storage.SNAPSHOT_VOLUME]
    assert snapshot_volumes == [data / "postgres/data"]


@pytest.mark.unit
@PLATFORMS
def test_parents_first(paths: SystemPaths) -> None:
    """No path is listed before a listed ancestor, and no root shared by scopes is listed.

    Args:
        paths (SystemPaths): Roots of one platform.
    """
    desired = [spec.path for spec in LayoutService(GenericFilesystem(), paths).desired()]
    for index, path in enumerate(desired):
        assert not any(later in path.parents for later in desired[index + 1 :]), path
    assert paths.config not in desired
    assert paths.data not in desired


@pytest.mark.unit
def test_macos_shared_root_has_no_duplicates() -> None:
    """Config and data share one root on macOS, and each path still appears once."""
    desired = [spec.path for spec in LayoutService(GenericFilesystem(), MACOS).desired()]
    assert len(desired) == len(set(desired))
    assert all(path.is_relative_to(SUPPORT) for path in desired if path != MACOS.cache)


@pytest.mark.unit
def test_windows_roaming_config_local_data() -> None:
    """On Windows only config paths roam; data and cache stay local."""
    for spec in LayoutService(GenericFilesystem(), WINDOWS).desired():
        root = ROAMING if spec.scope is DeleteScope.CONFIG else LOCAL
        assert spec.path.is_relative_to(root), spec.path
