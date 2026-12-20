"""Verify install as the user: outcomes, reruns, partial failure and the install record."""

from pathlib import Path

import pytest

from lychd.system.constants import PATH_INSTALL_RECORD
from lychd.system.layout import InstallPathOutcome, LayoutService, PathResult, PathSpec
from lychd.system.layout.filesystems import GenericFilesystem
from lychd.system.layout.record import read_record
from lychd.system.paths import SystemPaths


class FailingFilesystem(GenericFilesystem):
    """Real folders, except that creating one chosen path fails."""

    def __init__(self, failing: Path) -> None:
        """Choose the path whose creation fails.

        Args:
            failing (Path): Path that `ensure_path` reports as blocked.
        """
        self.failing = failing

    def ensure_path(self, spec: PathSpec) -> PathResult:
        """Block the chosen path and create every other one.

        Args:
            spec (PathSpec): The desired folder.

        Returns:
            PathResult: Blocked for the chosen path, otherwise the real result.
        """
        if spec.path == self.failing:
            return PathResult(spec.path, InstallPathOutcome.BLOCKED, "Permission denied")
        return super().ensure_path(spec)


def _roots(tmp_path: Path) -> SystemPaths:
    """Build separate config, data and cache roots under a temporary folder.

    Args:
        tmp_path (Path): Temporary parent folder.

    Returns:
        SystemPaths: Roots that do not exist yet.
    """
    return SystemPaths(tmp_path / "config", tmp_path / "data", tmp_path / "cache")


def _outcomes(service: LayoutService) -> dict[Path, InstallPathOutcome]:
    """Run install and index each path's outcome.

    Args:
        service (LayoutService): Service to install with.

    Returns:
        dict[Path, InstallPathOutcome]: Outcome per path.
    """
    return {result.path: result.outcome for result in service.install().results}


@pytest.mark.unit
def test_fresh_install_then_rerun(tmp_path: Path) -> None:
    """A fresh install creates and records every path; a rerun changes nothing.

    Args:
        tmp_path (Path): Temporary parent of the roots.
    """
    roots = _roots(tmp_path)
    service = LayoutService(GenericFilesystem(), roots)
    desired = {spec.path for spec in service.desired()}

    assert _outcomes(service) == dict.fromkeys(desired, InstallPathOutcome.CREATED)
    assert all(path.is_dir() for path in desired)
    record = roots.config / PATH_INSTALL_RECORD
    first = record.read_bytes()
    assert {entry.path for entry in read_record(record)} == desired

    assert _outcomes(service) == dict.fromkeys(desired, InstallPathOutcome.ALREADY_PRESENT)
    assert record.read_bytes() == first


@pytest.mark.unit
def test_existing_paths_are_not_recorded(tmp_path: Path) -> None:
    """A folder that existed before install is reported present and never recorded as owned.

    Args:
        tmp_path (Path): Temporary parent of the roots.
    """
    roots = _roots(tmp_path)
    (roots.data / "lab").mkdir(parents=True)

    outcomes = _outcomes(LayoutService(GenericFilesystem(), roots))

    assert outcomes[roots.data / "lab"] is InstallPathOutcome.ALREADY_PRESENT
    assert roots.data / "lab" not in {entry.path for entry in read_record(roots.config / PATH_INSTALL_RECORD)}


@pytest.mark.unit
def test_failure_skips_dependents_and_rerun_completes(tmp_path: Path) -> None:
    """A blocked folder skips the folders below it, keeps the rest, and a later run finishes.

    Args:
        tmp_path (Path): Temporary parent of the roots.
    """
    roots = _roots(tmp_path)
    animators = roots.config / "runes/animators"

    report = LayoutService(FailingFilesystem(animators), roots).install()
    results = {result.path: result for result in report.results}

    assert results[animators].outcome is InstallPathOutcome.BLOCKED
    for child in ("soulstones", "portals"):
        assert results[animators / child].outcome is InstallPathOutcome.BLOCKED
        assert results[animators / child].reason == "skipped: animators/ is blocked"
        assert not (animators / child).exists()
    assert results[roots.config / "runes"].outcome is InstallPathOutcome.CREATED
    assert results[roots.data / "core"].outcome is InstallPathOutcome.CREATED

    service = LayoutService(GenericFilesystem(), roots)
    outcomes = _outcomes(service)
    assert {path for path, outcome in outcomes.items() if outcome is InstallPathOutcome.CREATED} == {
        animators,
        animators / "soulstones",
        animators / "portals",
    }
    recorded = {entry.path for entry in read_record(roots.config / PATH_INSTALL_RECORD)}
    assert recorded == {spec.path for spec in service.desired()}


@pytest.mark.unit
def test_file_in_the_way_is_blocked(tmp_path: Path) -> None:
    """A file where a folder belongs is blocked and left alone.

    Args:
        tmp_path (Path): Temporary parent of the roots.
    """
    roots = _roots(tmp_path)
    roots.data.mkdir()
    (roots.data / "core").write_text("mine", encoding="utf-8")

    report = LayoutService(GenericFilesystem(), roots).install()

    blocked = [result for result in report.results if result.outcome is InstallPathOutcome.BLOCKED]
    assert [(result.path, result.reason) for result in blocked] == [(roots.data / "core", "a file is in the way")]
    assert (roots.data / "core").read_text(encoding="utf-8") == "mine"
