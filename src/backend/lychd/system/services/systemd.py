"""Register rootless Podman Quadlets with the operator's systemd user manager.

SystemdRegistrar owns the lychd/ subdirectory of Podman's search path and nothing outside it. Podman
searches subdirectories since 4.7, and the generated NetworkAlias key needs 5.2.
"""

import signal
import subprocess
from collections.abc import Callable, Mapping, Sequence
from contextlib import suppress
from pathlib import Path
from typing import Final, override

from lychd.config.constants import APP_NAME
from lychd.system.containers.output import check_owned, remove_directory, replace_directory
from lychd.system.linux.constants import QUADLET_SEARCH_DIR
from lychd.system.services.registration import (
    Change,
    Registration,
    RegistrationError,
    ServiceRegistrar,
    ServicesRunningError,
)

QUADLET_SUFFIXES: Final = frozenset({".container", ".network", ".volume"})
"""Kinds of file that bind generates."""


def systemctl(arguments: Sequence[str]) -> str:
    """Run systemctl for the current user's service manager.

    Args:
        arguments (Sequence[str]): Command and its operands, such as `["daemon-reload"]`.

    Returns:
        str: Standard output.

    Raises:
        RegistrationError: systemctl is missing or reports a failure.
    """
    try:
        result = subprocess.run(  # noqa: S603 - fixed program, and names come from generated files
            ["systemctl", "--user", *arguments],  # noqa: S607 - its location differs between distributions
            capture_output=True,
            text=True,
            check=True,
        )
    except OSError as error:
        message = f"systemctl cannot run: {error.strerror or error}"
        raise RegistrationError(message) from None
    except subprocess.CalledProcessError as error:
        message = f"systemctl --user {' '.join(arguments)} failed: {str(error.stderr).strip()}"
        raise RegistrationError(message) from None
    return result.stdout


def service_name(file_name: str) -> str:
    """Derive the unit name Podman generates from a Quadlet file name.

    Args:
        file_name (str): Quadlet file, such as lychd-vessel.container or lychd.network.

    Returns:
        str: Unit name, such as lychd-vessel.service or lychd-network.service.
    """
    stem, _, kind = file_name.rpartition(".")
    return f"{stem}.service" if kind == "container" else f"{stem}-{kind}.service"


class SystemdRegistrar(ServiceRegistrar):
    """Keep Podman's lychd/ search subdirectory equal to the generated Quadlets."""

    def __init__(self, config_home: Path, run: Callable[[Sequence[str]], str] = systemctl) -> None:
        """Locate the managed directory.

        Args:
            config_home (Path): The operator's XDG configuration home.
            run (Callable[[Sequence[str]], str]): Runs one systemctl command and returns its output.
        """
        self.search_dir = config_home / QUADLET_SEARCH_DIR
        self.directory = self.search_dir / APP_NAME
        # Renames need one filesystem, and the search directory may be a link to another one.
        self._staging = self.search_dir.resolve().parent
        self._run = run

    @override
    def plan(self, files: Mapping[str, str]) -> list[Registration]:
        """Compare generated Quadlets with the registered ones.

        Args:
            files (Mapping[str, str]): Quadlet contents keyed by file name.

        Returns:
            list[Registration]: Every file in either set, in name order.

        Raises:
            FileExistsError: The lychd/ directory holds files bind did not create, or another file in
                the search path has the same name. Podman would silently use only one of them.
                Also raised if a service of the same name comes from somewhere else.
            RegistrationError: The user manager cannot be reached.
            OSError: The registered files cannot be read.
        """
        current = self._registered()
        foreign = [
            path
            for path in sorted(self.search_dir.rglob("*"))
            if path.name in files and self.directory not in path.parents
        ]
        if foreign:
            message = f"{', '.join(map(str, foreign))} would hide a LychD service of the same name. Move it away."
            raise FileExistsError(message)
        names = sorted(current.keys() | files.keys())
        self._check_services(names)
        plan: list[Registration] = []
        for name in names:
            if name not in files:
                change = Change.REMOVED
            elif name not in current:
                change = Change.CREATED
            else:
                change = Change.PRESENT if current[name] == files[name] else Change.CHANGED
            service = service_name(name)
            running = self._show(service, "ActiveState") not in {"inactive", "failed"}
            plan.append(Registration(self.directory / name, service, change, running))
        return plan

    @override
    def apply(self, files: Mapping[str, str], *, force_stop: bool) -> list[Registration]:
        """Stop every service, swap the directory, and reload the user manager.

        Services stop before the swap, while systemd still knows how to stop them. After the reload,
        each service must come from its new file. Otherwise the previous files return and the
        stopped services start again. After a successful change they stay stopped.

        Args:
            files (Mapping[str, str]): Quadlet contents keyed by file name. Empty removes the directory.
            force_stop (bool): Stop running services instead of refusing.

        Returns:
            list[Registration]: The plan that was applied, with the services that were running before.

        Raises:
            FileExistsError: A file bind did not create is in the way.
            ServicesRunningError: A container is running and force_stop is False. Nothing was changed.
            RegistrationError: A service cannot stop, systemd did not load every Quadlet, or the
                operator pressed Ctrl-C. The previous files are back in place. Also raised before any
                change if the search directory is a mount point.
            OSError: A file cannot be read, written or replaced.
        """
        plan = self.plan(files)
        # The network counts as running long after its containers stop, so it never blocks a change.
        containers = [item.service for item in plan if item.running and item.path.suffix == ".container"]
        if containers and not force_stop:
            raise ServicesRunningError(containers)
        if self.search_dir.exists() and self.search_dir.stat().st_dev != self._staging.stat().st_dev:
            message = (
                f"{self.search_dir} is a separate filesystem from {self._staging}, so bind cannot swap files there."
            )
            raise RegistrationError(message)
        previous = self._registered()
        stopping = [item.service for item in plan if item.running]
        # Containers hold the network open, so it stops last.
        stopping.sort(key=lambda service: service.endswith("-network.service"))
        try:
            if stopping:
                self._run(["stop", *stopping])
            if files != previous:
                self._write(files)
            self._run(["daemon-reload"])
            self._verify(files)
        except (OSError, RegistrationError, KeyboardInterrupt) as error:
            problems = self._restore(previous, stopping)
            outcome = (
                f" Recovery also failed: {'; '.join(problems)}" if problems else " The previous services are back."
            )
            message = f"{str(error) or 'Interrupted'}.{outcome}"
            raise RegistrationError(message) from error
        # A container that crashed or was killed on stop leaves a failed entry, even for a unit that no
        # longer exists. systemd reports an error for services that it has already forgotten.
        removed = [item.service for item in plan if item.change is Change.REMOVED and not item.running]
        if stopping or removed:
            with suppress(RegistrationError):
                self._run(["reset-failed", *stopping, *removed])
        return plan

    def running_containers(self) -> list[str]:
        """List LychD's running services, including any whose Quadlet file is gone.

        systemd keeps running a service after its file is deleted, until the service stops.

        Returns:
            list[str]: Unit names. The network is left out, because it outlives its containers.

        Raises:
            RegistrationError: The user manager cannot be reached.
        """
        states = "--state=active,activating,reloading,deactivating"
        output = self._run(["list-units", "--plain", "--no-legend", states, f"{APP_NAME}-*.service"])
        names = [line.split()[0] for line in output.splitlines() if line.strip()]
        return [name for name in names if name != service_name(f"{APP_NAME}.network")]

    def _registered(self) -> dict[str, str]:
        """Read the Quadlets currently in the managed directory.

        Returns:
            dict[str, str]: File contents keyed by name, without the ownership marker.

        Raises:
            FileExistsError: The directory holds files bind did not create.
            OSError: A file cannot be read.
        """
        check_owned(self.directory)
        if not self.directory.is_dir():
            return {}
        files = [path for path in sorted(self.directory.iterdir()) if path.is_file() and not path.name.startswith(".")]
        if strays := [path for path in files if path.suffix not in QUADLET_SUFFIXES]:
            message = f"{', '.join(map(str, strays))} was not created by lychd bind and would be deleted. Move it away."
            raise FileExistsError(message)
        return {path.name: path.read_text(encoding="utf-8") for path in files}

    def _check_services(self, names: Sequence[str]) -> None:
        """Refuse services that systemd loaded from elsewhere, before anything could stop them.

        Args:
            names (Sequence[str]): Quadlets to register, keep or remove.

        Raises:
            FileExistsError: Names each service that does not come from the managed directory.
            RegistrationError: The user manager cannot be reached.
        """
        foreign: list[str] = []
        for name in names:
            service = service_name(name)
            # A service that bind has yet to register is not-found, and so is one whose file was deleted.
            if not self._is_loaded_from(name) and self._show(service, "LoadState") != "not-found":
                foreign.append(f"{service} ({self._show(service, 'FragmentPath') or 'unknown file'})")
        if foreign:
            message = f"{', '.join(foreign)} was not created by lychd bind. Rename or remove it first."
            raise FileExistsError(message)

    def _is_loaded_from(self, name: str) -> bool:
        """Check that systemd generated a service from the managed Quadlet.

        Args:
            name (str): Quadlet file name.

        Returns:
            bool: False if the service is unknown to systemd or comes from another file.
        """
        # Podman reports the path with symbolic links resolved.
        return Path(self._show(service_name(name), "SourcePath")) == (self.directory / name).resolve()

    def _write(self, files: Mapping[str, str]) -> None:
        """Replace the managed directory, or remove it when no files remain.

        Args:
            files (Mapping[str, str]): Quadlet contents keyed by file name.

        Raises:
            FileExistsError: The directory holds files bind did not create.
            OSError: A file cannot be written, replaced or removed.
        """
        if files:
            replace_directory(self.directory, files, self._staging)
        else:
            remove_directory(self.directory, self._staging)

    def _verify(self, files: Mapping[str, str]) -> None:
        """Check that systemd loaded every service from its file. A reload succeeds even if Podman rejects one.

        Args:
            files (Mapping[str, str]): Quadlets that must be registered.

        Raises:
            RegistrationError: Names each service that is missing or comes from another file.
        """
        missing = [name for name in sorted(files) if not self._is_loaded_from(name)]
        if missing:
            message = f"systemd did not load {', '.join(missing)} from {self.directory}"
            raise RegistrationError(message)

    def _restore(self, previous: Mapping[str, str], stopped: Sequence[str]) -> list[str]:
        """Return to the previous definitions after a failure, continuing past further errors.

        Ctrl-C is ignored until recovery ends, also by the systemctl processes it starts.

        Args:
            previous (Mapping[str, str]): Quadlets registered before the change.
            stopped (Sequence[str]): Services that were running and may have been stopped.

        Returns:
            list[str]: One message per recovery step that failed.
        """
        problems: list[str] = []
        steps: list[Callable[[], object]] = [
            lambda: self._write(previous),
            lambda: self._run(["daemon-reload"]),
        ]
        if stopped:
            # A service can take minutes to become ready; recovery only requests the start.
            steps.append(lambda: self._run(["start", "--no-block", *stopped]))
        handler = signal.signal(signal.SIGINT, signal.SIG_IGN)
        try:
            for step in steps:
                try:
                    step()
                except (OSError, RegistrationError) as error:
                    problems.append(str(error))
        finally:
            signal.signal(signal.SIGINT, handler)
        return problems

    def _show(self, service: str, name: str) -> str:
        """Read one property of a service.

        Args:
            service (str): Unit name, which may be unknown to systemd.
            name (str): systemd property, such as ActiveState.

        Returns:
            str: The value, empty if unset.

        Raises:
            RegistrationError: The user manager cannot be reached.
        """
        return self._run(["show", f"--property={name}", "--value", service]).strip()
