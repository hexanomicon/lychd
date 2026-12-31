"""Verify the order, prompts and exit codes of `lychd install` and `lychd uninstall`."""

import os
import sys
from collections.abc import Mapping
from pathlib import Path
from unittest.mock import Mock

import pytest
from click.testing import CliRunner

from lychd.cli import commands
from lychd.system import paths
from lychd.system.services import systemd
from lychd.system.services.registration import Change, Registration, RegistrationError

pytestmark = [pytest.mark.unit, pytest.mark.skipif(sys.platform != "linux", reason="uninstall supports only Linux")]


class FakeRegistrar:
    """Hold one registered container.

    Attributes:
        directory (Path): Registered definitions.
        running (bool): Whether the container is active.
        error (str | None): Failure raised while unregistering.
    """

    def __init__(self, directory: Path) -> None:
        """Register one container.

        Args:
            directory (Path): Folder for the definitions.
        """
        self.directory = directory
        self.running = False
        self.error: str | None = None
        directory.mkdir()

    def plan(self, _files: Mapping[str, str]) -> list[Registration]:
        """Report the container.

        Args:
            _files (Mapping[str, str]): Ignored.

        Returns:
            list[Registration]: The container, which would be removed.
        """
        path = self.directory / "lychd-vessel.container"
        return [Registration(path, "lychd-vessel.service", Change.REMOVED, running=self.running)]

    def running_containers(self) -> list[str]:
        """Report the container if it runs, even without its definition.

        Returns:
            list[str]: Running services.
        """
        return ["lychd-vessel.service"] if self.running else []

    def apply(self, files: Mapping[str, str], *, force_stop: bool) -> list[Registration]:
        """Unregister the container without stopping it.

        Args:
            files (Mapping[str, str]): Must be empty.
            force_stop (bool): Must be False.

        Returns:
            list[Registration]: The removed container.

        Raises:
            RegistrationError: The test asked for a failure.
        """
        assert not files
        assert not force_stop
        if self.error:
            raise RegistrationError(self.error)
        plan = self.plan(files)
        self.directory.rmdir()
        return plan


@pytest.fixture
def roots(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> paths.SystemRoots:
    """Install LychD in a temporary directory.

    Args:
        tmp_path (Path): Temporary directory.
        monkeypatch (pytest.MonkeyPatch): Points the CLI at the temporary directory.

    Returns:
        paths.SystemRoots: Installed roots.
    """
    resolved = paths.SystemRoots(tmp_path / "config/lychd", tmp_path / "data/lychd", tmp_path / "cache/lychd")
    monkeypatch.setattr(paths, "get_paths", lambda: resolved)
    result = CliRunner().invoke(commands.cli, ["install"])
    assert result.exit_code == 0, result.output
    return resolved


@pytest.fixture
def registrar(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeRegistrar:
    """Replace the systemd registrar.

    Args:
        tmp_path (Path): Holds the definitions.
        monkeypatch (pytest.MonkeyPatch): Replaces the registrar class.

    Returns:
        FakeRegistrar: Registrar with one container.
    """
    fake = FakeRegistrar(tmp_path / "units")

    def create(_config_home: Path) -> FakeRegistrar:
        """Return the shared fake.

        Args:
            _config_home (Path): Ignored.

        Returns:
            FakeRegistrar: The fake.
        """
        return fake

    monkeypatch.setattr(systemd, "SystemdRegistrar", create)
    return fake


def test_clean_reinstall(roots: paths.SystemRoots, registrar: FakeRegistrar) -> None:
    """Keep only lab/ with --keep-lab, install again, then remove everything by default.

    Args:
        roots (paths.SystemRoots): Installed roots.
        registrar (FakeRegistrar): Registered services.
    """
    runner = CliRunner()
    result = runner.invoke(commands.cli, ["uninstall", "--keep-lab"], input="y\n")
    assert result.exit_code == 0, result.output
    assert not registrar.directory.exists()
    assert not roots.config.exists()
    assert list(roots.data.iterdir()) == [roots.data / "lab"]

    assert runner.invoke(commands.cli, ["install"]).exit_code == 0
    assert runner.invoke(commands.cli, ["uninstall", "--yes"]).exit_code == 0
    assert not roots.data.exists()
    again = runner.invoke(commands.cli, ["uninstall"])
    assert again.exit_code == 0
    assert "Nothing to uninstall." in again.output


@pytest.mark.parametrize("answer", ["n\n", ""])
def test_cancel_changes_nothing(roots: paths.SystemRoots, registrar: FakeRegistrar, answer: str) -> None:
    """Exit with 1 and keep files and services on "no" or without an answer.

    Args:
        roots (paths.SystemRoots): Installed roots.
        registrar (FakeRegistrar): Registered services.
        answer (str): Input at the prompt.
    """
    result = CliRunner().invoke(commands.cli, ["uninstall"], input=answer)
    assert result.exit_code == 1
    assert roots.config_file.is_file()
    assert registrar.directory.is_dir()


@pytest.mark.parametrize("problem", ["running", "unregister"])
def test_services_block_deletion_even_with_yes(
    roots: paths.SystemRoots, registrar: FakeRegistrar, problem: str
) -> None:
    """Delete nothing while LychD runs or when unregistering fails.

    Args:
        roots (paths.SystemRoots): Installed roots.
        registrar (FakeRegistrar): Registered services.
        problem (str): What goes wrong.
    """
    registrar.running = problem == "running"
    registrar.error = "systemd refused" if problem == "unregister" else None
    result = CliRunner().invoke(commands.cli, ["uninstall", "--yes"])
    assert result.exit_code == 1
    assert ("LychD is running" if problem == "running" else "systemd refused") in result.output
    assert roots.config_file.is_file()
    assert (roots.data / "postgres/data").is_dir()


def test_service_without_definition_blocks_deletion(roots: paths.SystemRoots, registrar: FakeRegistrar) -> None:
    """Keep the database when a container still runs after its definition was deleted by hand.

    Args:
        roots (paths.SystemRoots): Installed roots.
        registrar (FakeRegistrar): Running service, whose definition this test deletes.
    """
    registrar.running = True
    registrar.directory.rmdir()
    result = CliRunner().invoke(commands.cli, ["uninstall", "--yes"])
    assert result.exit_code == 1
    assert "LychD is running" in result.output
    assert (roots.data / "postgres/data").is_dir()


@pytest.mark.usefixtures("registrar")
def test_unsafe_path_blocks_deletion(roots: paths.SystemRoots, tmp_path: Path) -> None:
    """Name the unsafe path, and delete and unregister nothing.

    Args:
        roots (paths.SystemRoots): Installed roots.
        tmp_path (Path): Receives the real folder.
    """
    (roots.data / "core").rename(tmp_path / "moved")
    (roots.data / "core").symlink_to(tmp_path / "moved", target_is_directory=True)
    result = CliRunner().invoke(commands.cli, ["uninstall", "--yes"])
    assert result.exit_code == 1
    assert str(roots.data / "core") in result.output
    assert roots.config_file.is_file()
    assert (tmp_path / "units").is_dir()


@pytest.mark.parametrize("command", ["install", "uninstall"])
def test_root_is_refused(roots: paths.SystemRoots, monkeypatch: pytest.MonkeyPatch, command: str) -> None:
    """Refuse root before any change.

    Args:
        roots (paths.SystemRoots): Installed roots.
        monkeypatch (pytest.MonkeyPatch): Simulates root.
        command (str): Command to run.
    """
    monkeypatch.setattr("os.geteuid", lambda: 0)
    result = CliRunner().invoke(commands.cli, [command])
    assert result.exit_code == 1
    assert "not as root" in result.output
    assert roots.config_file.is_file()


@pytest.mark.usefixtures("registrar")
def test_admin_instructions_repeat_the_flags(roots: paths.SystemRoots, monkeypatch: pytest.MonkeyPatch) -> None:
    """Never suggest a rerun that would delete a database the operator asked to keep.

    Args:
        roots (paths.SystemRoots): Installed roots.
        monkeypatch (pytest.MonkeyPatch): Simulates a folder of another user.
    """
    locked, access, user = roots.data / "core", os.access, os.getuid()
    monkeypatch.setattr(os, "access", lambda path, mode: path != locked and access(path, mode))  # pyright: ignore[reportUnknownArgumentType, reportUnknownLambdaType]
    monkeypatch.setattr(os, "getuid", Mock(return_value=user + 1))

    result = CliRunner().invoke(commands.cli, ["uninstall", "--yes", "--keep-database"])

    assert result.exit_code == 1
    assert "lychd uninstall --keep-database --yes" in result.output
    assert (roots.data / "reactor/admin-uninstall.sh").is_file()
    assert roots.config_file.is_file()
