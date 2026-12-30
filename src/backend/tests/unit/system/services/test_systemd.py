"""Verify that registration swaps Quadlets together and recovers from systemd failures."""

import signal
from collections.abc import Sequence
from pathlib import Path

import pytest

from lychd.system.services.registration import Change, RegistrationError, ServicesRunningError
from lychd.system.services.systemd import SystemdRegistrar

OLD = {"lychd.network": "n", "lychd-vessel.container": "v1", "lychd-soulstone-qwen.container": "q"}
NEW = {"lychd.network": "n", "lychd-vessel.container": "v2", "lychd-postgres.container": "p"}


class FakeSystemd:
    """Answer systemctl calls from the files on disk and record the changes requested.

    Attributes:
        calls (list[list[str]]): Commands other than show, in order.
        running (set[str]): Services reported as active.
        fail (str | None): Command that fails once.
        interrupt (bool): Whether that failure is Ctrl-C instead of a systemctl error.
        rejected (str | None): Quadlet that Podman refuses to generate.
        foreign (set[str]): Services defined by the operator outside LychD.
    """

    def __init__(self, config_home: Path) -> None:
        """Start with nothing running.

        Args:
            config_home (Path): Configuration home that holds the Quadlets.
        """
        self.directory = config_home / "containers" / "systemd" / "lychd"
        self.calls: list[list[str]] = []
        self.running: set[str] = set()
        self.fail: str | None = None
        self.interrupt = False
        self.rejected: str | None = None
        self.foreign: set[str] = set()

    def __call__(self, arguments: Sequence[str]) -> str:
        """Run one fake command.

        Args:
            arguments (Sequence[str]): systemctl arguments.

        Returns:
            str: The requested property, or nothing.

        Raises:
            RegistrationError: The command is set to fail.
            KeyboardInterrupt: The command is set to be interrupted.
        """
        command, *rest = arguments
        if command != "show":
            self.calls.append(list(arguments))
            if command == self.fail:
                self.fail = None
                if self.interrupt:
                    raise KeyboardInterrupt
                message = f"{command} failed"
                raise RegistrationError(message)
            return ""
        service = rest[-1].removesuffix(".service")
        if "ActiveState" in rest[0]:
            return "active\n" if rest[-1] in self.running else "inactive\n"
        if "LoadState" in rest[0]:
            return "loaded\n" if rest[-1] in self.foreign else "not-found\n"
        if "FragmentPath" in rest[0]:
            return f"/home/me/.config/systemd/user/{rest[-1]}\n"
        if rest[-1] in self.foreign:
            return "\n"
        stem = service.removesuffix("-network")
        path = self.directory / (f"{stem}.network" if stem != service else f"{service}.container")
        return f"{path.resolve()}\n" if path.is_file() and path.name != self.rejected else "\n"


@pytest.fixture
def systemd(tmp_path: Path) -> FakeSystemd:
    """Provide a fake user manager.

    Args:
        tmp_path (Path): Configuration home.

    Returns:
        FakeSystemd: Manager without services.
    """
    return FakeSystemd(tmp_path)


def _files(directory: Path) -> dict[str, str]:
    """Read the registered Quadlets.

    Args:
        directory (Path): Managed directory, which may not exist.

    Returns:
        dict[str, str]: Visible files by name.
    """
    return {path.name: path.read_text() for path in directory.glob("[!.]*")}


@pytest.mark.unit
def test_plan_changes_nothing(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Classify every file without touching the disk or services.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    systemd.calls.clear()

    plan = registrar.plan(NEW)

    assert {item.service: item.change for item in plan} == {
        "lychd-network.service": Change.PRESENT,
        "lychd-postgres.service": Change.CREATED,
        "lychd-soulstone-qwen.service": Change.REMOVED,
        "lychd-vessel.service": Change.CHANGED,
    }
    assert systemd.calls == []
    assert _files(registrar.directory) == OLD


@pytest.mark.unit
def test_running_services_block_a_change(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Refuse before touching anything, even if the running service's own definition stays the same.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    systemd.calls.clear()
    systemd.running = {"lychd-network.service", "lychd-vessel.service"}

    with pytest.raises(ServicesRunningError) as caught:
        registrar.apply(OLD | {"lychd-postgres.container": "p"}, force_stop=False)

    assert caught.value.services == ["lychd-vessel.service"]
    assert systemd.calls == []
    assert _files(registrar.directory) == OLD


@pytest.mark.unit
def test_a_leftover_network_does_not_block_a_change(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Accept the state after every container stopped, when systemd still reports the network as active.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    systemd.running = {"lychd-network.service"}

    registrar.apply(NEW, force_stop=False)

    assert _files(registrar.directory) == NEW


@pytest.mark.unit
def test_force_stop_stops_everything_before_the_swap(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Stop running services, then reload, and start none of them. Leave no staging files behind.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    systemd.calls.clear()
    systemd.running = {"lychd-soulstone-qwen.service", "lychd-vessel.service"}

    registrar.apply(NEW, force_stop=True)

    stopped = ["lychd-soulstone-qwen.service", "lychd-vessel.service"]
    assert systemd.calls == [["stop", *stopped], ["daemon-reload"], ["reset-failed", *stopped]]
    assert _files(registrar.directory) == NEW
    assert [path.name for path in (tmp_path / "containers").iterdir()] == ["systemd"]


@pytest.mark.unit
@pytest.mark.parametrize(("fail", "rejected"), [("daemon-reload", None), (None, "lychd-postgres.container")])
def test_failure_restores_files_and_running_services(
    tmp_path: Path, systemd: FakeSystemd, fail: str | None, rejected: str | None
) -> None:
    """Return to the old set if the reload fails or Podman silently skips a file.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
        fail (str | None): Command that fails once.
        rejected (str | None): Quadlet that never becomes a service.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    systemd.running = {"lychd-soulstone-qwen.service"}
    systemd.fail, systemd.rejected = fail, rejected

    with pytest.raises(RegistrationError, match="The previous services are back"):
        registrar.apply(NEW, force_stop=True)

    assert _files(registrar.directory) == OLD
    assert systemd.calls[-2:] == [["daemon-reload"], ["start", "--no-block", "lychd-soulstone-qwen.service"]]


@pytest.mark.unit
@pytest.mark.parametrize("force_stop", [True, False])
def test_operator_service_is_never_stopped(tmp_path: Path, systemd: FakeSystemd, *, force_stop: bool) -> None:
    """Refuse a running service of the same name that bind did not create, before stopping anything.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
        force_stop (bool): Whether running services may be stopped.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    systemd.foreign = systemd.running = {"lychd-vessel.service"}

    with pytest.raises(FileExistsError, match=r"/systemd/user/lychd-vessel\.service\) was not created by lychd bind"):
        registrar.apply({"lychd-vessel.container": "x"}, force_stop=force_stop)

    assert systemd.calls == []
    assert not registrar.directory.exists()


@pytest.mark.unit
@pytest.mark.parametrize("command", ["stop", "daemon-reload"])
def test_ctrl_c_restores_files_and_running_services(tmp_path: Path, systemd: FakeSystemd, command: str) -> None:
    """Bring everything back if the operator interrupts a slow stop or reload.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
        command (str): Command running when Ctrl-C arrives.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    systemd.running = {"lychd-soulstone-qwen.service"}
    systemd.fail, systemd.interrupt = command, True

    with pytest.raises(RegistrationError, match=r"Interrupted\. The previous services are back"):
        registrar.apply(NEW, force_stop=True)

    assert _files(registrar.directory) == OLD
    assert systemd.calls[-1] == ["start", "--no-block", "lychd-soulstone-qwen.service"]


@pytest.mark.unit
def test_removed_services_leave_no_failed_entry(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Clear the failed state of a service that crashed before its rune was deleted.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager, which reports the service as not running.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply({"lychd-soulstone-crash.container": "x"}, force_stop=False)

    registrar.apply({}, force_stop=False)

    assert systemd.calls[-1] == ["reset-failed", "lychd-soulstone-crash.service"]


@pytest.mark.unit
def test_failed_first_registration_leaves_no_directory(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Undo a first registration completely.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    systemd.fail = "daemon-reload"

    with pytest.raises(RegistrationError):
        registrar.apply(NEW, force_stop=True)

    assert not registrar.directory.exists()


@pytest.mark.unit
def test_empty_set_removes_everything_and_stops_the_network_last(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Remove only the managed directory.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    other = registrar.search_dir / "mine.container"
    other.write_text("keep")
    systemd.calls.clear()
    systemd.running = {"lychd-network.service", "lychd-vessel.service"}

    registrar.apply({}, force_stop=True)

    assert systemd.calls[0] == ["stop", "lychd-vessel.service", "lychd-network.service"]
    assert list(registrar.search_dir.iterdir()) == [other]


@pytest.mark.unit
@pytest.mark.parametrize("location", ["lychd/mine.container", "lychd-vessel.container", "other/lychd-vessel.container"])
def test_operator_files_block_registration(tmp_path: Path, systemd: FakeSystemd, location: str) -> None:
    """Refuse an unowned directory, and a same-named file that Podman could pick instead.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
        location (str): Operator's file under the search directory.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    mine = registrar.search_dir / location
    mine.parent.mkdir(parents=True)
    mine.write_text("keep")

    with pytest.raises(FileExistsError):
        registrar.apply(NEW, force_stop=True)

    assert mine.read_text() == "keep"
    assert systemd.calls == []


@pytest.mark.unit
def test_second_ctrl_c_does_not_stop_recovery(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Ignore Ctrl-C while the previous services come back, and react to it again afterwards.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """

    def run(arguments: Sequence[str]) -> str:
        """Press Ctrl-C whenever recovery starts a service.

        Args:
            arguments (Sequence[str]): systemctl arguments.

        Returns:
            str: The fake manager's answer.
        """
        if arguments[0] == "start":
            signal.raise_signal(signal.SIGINT)
        return systemd(arguments)

    registrar = SystemdRegistrar(tmp_path, run)
    registrar.apply(OLD, force_stop=False)
    systemd.running = {"lychd-soulstone-qwen.service"}
    systemd.fail, systemd.interrupt = "stop", True
    handler = signal.getsignal(signal.SIGINT)

    with pytest.raises(RegistrationError, match="The previous services are back"):
        registrar.apply(NEW, force_stop=True)

    assert systemd.calls[-1] == ["start", "--no-block", "lychd-soulstone-qwen.service"]
    assert signal.getsignal(signal.SIGINT) is handler


@pytest.mark.unit
def test_stray_file_is_named_and_kept(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Refuse to delete a file of a kind bind never generates.

    Args:
        tmp_path (Path): Configuration home.
        systemd (FakeSystemd): Fake user manager.
    """
    registrar = SystemdRegistrar(tmp_path, systemd)
    registrar.apply(OLD, force_stop=False)
    note = registrar.directory / "README"
    note.write_text("keep")

    with pytest.raises(FileExistsError, match="README was not created by lychd bind"):
        registrar.apply(NEW, force_stop=True)

    assert note.read_text() == "keep"


@pytest.mark.unit
def test_linked_search_directory_stages_beside_its_target(tmp_path: Path, systemd: FakeSystemd) -> None:
    """Keep temporary files on the filesystem that a linked search directory points to.

    Args:
        tmp_path (Path): Configuration home, and the parent of the link's target.
        systemd (FakeSystemd): Fake user manager.
    """
    target = tmp_path / "dotfiles" / "systemd"
    target.mkdir(parents=True)
    systemd.directory.parent.parent.mkdir()
    try:
        systemd.directory.parent.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("this account cannot create symbolic links")
    registrar = SystemdRegistrar(tmp_path, systemd)
    # Nothing can be staged beside the link itself.
    systemd.directory.parent.parent.chmod(0o500)
    try:
        registrar.apply(OLD, force_stop=False)
        registrar.apply(NEW, force_stop=False)
    finally:
        systemd.directory.parent.parent.chmod(0o700)

    assert _files(target / "lychd") == NEW
    assert [path.name for path in target.parent.iterdir()] == ["systemd"]


def test_running_containers_leave_out_the_network(tmp_path: Path) -> None:
    """Read unit names from systemctl's table, without the network that outlives its containers.

    Args:
        tmp_path (Path): Configuration home without Quadlets.
    """

    def run(_arguments: Sequence[str]) -> str:
        """Answer list-units.

        Args:
            _arguments (Sequence[str]): Ignored.

        Returns:
            str: One container and the network.
        """
        return (
            "lychd-network.service loaded active exited LychD network\n"
            "lychd-postgres.service loaded active running PostgreSQL\n"
        )

    assert SystemdRegistrar(tmp_path, run).running_containers() == ["lychd-postgres.service"]
