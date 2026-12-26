"""Verify the supervisor that runs HTTP and the Ghoul in one container, without starting any process."""

from __future__ import annotations

import socket
import subprocess
from dataclasses import replace
from typing import TYPE_CHECKING

import pytest

from lychd.config.server import ServerSettings
from lychd.runtime import Listener, Supervisor, SupervisorConfig, build_commands, listener_check, resolve_listener
from lychd.server.ghoul_state import GhoulPhase, GhoulState

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

HTTP = ("http",)
GHOUL = ("ghoul",)
CONFIG = SupervisorConfig(
    http_command=HTTP,
    ghoul_command=GHOUL,
    listener_timeout=10.0,
    settle=2.0,
    tick=1.0,
    heartbeat=5.0,
    max_restarts=2,
    restart_window=100.0,
    backoff_initial=1.0,
    backoff_max=4.0,
    drain_timeout=7.0,
    stop_timeout=3.0,
)


class FakeProcess:
    """A child process whose life the test scripts."""

    def __init__(self, name: str, *, ignores_terminate: bool = False) -> None:
        """Create a running process.

        Args:
            name (str): Which command started it.
            ignores_terminate (bool): Whether it must be killed, because terminate does not stop it.
        """
        self.name = name
        self.code: int | None = None
        self.ignores_terminate = ignores_terminate
        self.events: list[str] = []

    def poll(self) -> int | None:
        """Return the exit code, or None while running."""
        return self.code

    def terminate(self) -> None:
        """Record the request and exit unless the process ignores it."""
        self.events.append("terminate")
        if not self.ignores_terminate:
            self.code = 0

    def kill(self) -> None:
        """Record the kill and exit."""
        self.events.append("kill")
        self.code = -9

    def wait(self, timeout: float | None = None) -> int:
        """Return the exit code, or time out for a process that ignores terminate."""
        self.events.append(f"wait:{timeout}")
        if self.code is None:
            raise subprocess.TimeoutExpired(self.name, timeout or 0)
        return self.code


class FakeClock:
    """A clock that jumps forward on sleep and lets the test act on every tick."""

    def __init__(self) -> None:
        """Start at time 1000."""
        self.now = 1000.0
        self.ticks = 0
        self.on_tick: Callable[[int], None] = lambda _tick: None

    def monotonic(self) -> float:
        """Return the fake time."""
        return self.now

    def time(self) -> float:
        """Return the fake Unix time."""
        return self.now

    def sleep(self, seconds: float) -> None:
        """Advance the fake time and run the tick hook."""
        self.now += seconds
        self.ticks += 1
        self.on_tick(self.ticks)


class Harness:
    """Wires a supervisor to fake processes and a fake clock."""

    def __init__(self, config: SupervisorConfig = CONFIG, *, listening_after: int = 0) -> None:
        """Create the supervisor.

        Args:
            config (SupervisorConfig): Limits to use.
            listening_after (int): Tick after which the fake HTTP accepts connections.
        """
        self.clock = FakeClock()
        self.processes: dict[str, list[FakeProcess]] = {"http": [], "ghoul": []}
        self.states: list[GhoulState] = []
        self.stop = False
        self.listening_after = listening_after
        self.supervisor = Supervisor(
            config,
            launch=self.launch_process,
            listener_ready=lambda: self.clock.ticks >= self.listening_after,
            write=self.states.append,
            clock=self.clock,
            stop_requested=lambda: self.stop,
        )

    def launch_process(self, command: Sequence[str]) -> FakeProcess:
        """Start a fake process and remember it.

        Args:
            command (Sequence[str]): Command to start.

        Returns:
            FakeProcess: The new process.
        """
        name = "http" if tuple(command) == HTTP else "ghoul"
        process = FakeProcess(name)
        self.processes[name].append(process)
        return process

    def phases(self) -> list[GhoulPhase]:
        """Return the recorded phases without repeats.

        Returns:
            list[GhoulPhase]: Phases in the order they were first written.
        """
        seen: list[GhoulPhase] = []
        for state in self.states:
            if not seen or seen[-1] is not state.phase:
                seen.append(state.phase)
        return seen


@pytest.mark.unit
def test_ghoul_starts_only_after_http_accepts_connections() -> None:
    """Hold the Ghoul back until the listener is up, so that it never claims work first."""
    harness = Harness(listening_after=3)

    def hook(tick: int) -> None:
        if tick <= 3:
            assert harness.processes["ghoul"] == []
        if tick == 8:
            harness.stop = True

    harness.clock.on_tick = hook

    assert harness.supervisor.run() == 0
    assert len(harness.processes["ghoul"]) == 1
    assert harness.phases()[:3] == [GhoulPhase.STARTING, GhoulPhase.RUNNING, GhoulPhase.STOPPING]


@pytest.mark.unit
def test_ghoul_counts_as_running_only_after_it_settles() -> None:
    """Keep the phase at starting until the Ghoul has stayed alive for the settle time."""
    harness = Harness()
    harness.clock.on_tick = lambda tick: setattr(harness, "stop", tick >= 6)

    harness.supervisor.run()

    running = [state for state in harness.states if state.phase is GhoulPhase.RUNNING]
    assert running
    assert running[0].updated_at - 1000.0 >= CONFIG.settle


@pytest.mark.unit
def test_stop_request_drains_the_ghoul_before_http() -> None:
    """Stop the Ghoul first so that it can finish its jobs while HTTP still serves, then stop HTTP."""
    harness = Harness()
    harness.clock.on_tick = lambda tick: setattr(harness, "stop", tick >= 5)

    assert harness.supervisor.run() == 0

    ghoul, http = harness.processes["ghoul"][0], harness.processes["http"][0]
    assert ghoul.events == ["terminate", f"wait:{CONFIG.drain_timeout}"]
    assert http.events == ["terminate", f"wait:{CONFIG.stop_timeout}"]
    assert harness.states[-1].phase is GhoulPhase.STOPPING


@pytest.mark.unit
def test_process_that_ignores_the_stop_request_is_killed() -> None:
    """Kill a Ghoul that does not drain within the allowed time."""
    harness = Harness()
    original = harness.launch_process

    def stubborn(command: Sequence[str]) -> FakeProcess:
        process = original(command)
        process.ignores_terminate = tuple(command) == GHOUL
        return process

    harness.supervisor.launch = stubborn
    harness.clock.on_tick = lambda tick: setattr(harness, "stop", tick >= 5)

    assert harness.supervisor.run() == 0

    assert harness.processes["ghoul"][0].events == ["terminate", f"wait:{CONFIG.drain_timeout}", "kill", "wait:None"]


@pytest.mark.unit
def test_http_exit_stops_the_ghoul_and_the_supervisor() -> None:
    """Exit with HTTP's code so that the service manager sees the failure."""
    harness = Harness()

    def hook(tick: int) -> None:
        if tick == 5:
            harness.processes["http"][0].code = 3

    harness.clock.on_tick = hook

    assert harness.supervisor.run() == 3
    assert harness.processes["ghoul"][0].events[0] == "terminate"
    assert harness.states[-1].phase is GhoulPhase.FAILED


@pytest.mark.unit
def test_http_exiting_with_zero_on_its_own_is_still_a_failure() -> None:
    """Report a nonzero exit, because Vessel must not end quietly."""
    harness = Harness()
    harness.clock.on_tick = lambda tick: harness.processes["http"][0].__setattr__("code", 0 if tick == 2 else None)

    assert harness.supervisor.run() == 1


@pytest.mark.unit
def test_listener_that_never_opens_ends_the_start() -> None:
    """Give up after the listener timeout, stop HTTP and never start the Ghoul."""
    harness = Harness(listening_after=10_000)

    assert harness.supervisor.run() == 1

    assert harness.processes["ghoul"] == []
    assert harness.processes["http"][0].events[0] == "terminate"
    assert harness.states[-1].phase is GhoulPhase.FAILED


@pytest.mark.unit
def test_crashed_ghoul_is_restarted_after_a_backoff_while_http_keeps_serving() -> None:
    """Restart a crashed Ghoul with a pause and keep HTTP untouched."""
    harness = Harness()

    def hook(tick: int) -> None:
        if tick == 5:
            harness.processes["ghoul"][0].code = 1
        harness.stop = tick >= 12

    harness.clock.on_tick = hook

    harness.supervisor.run()

    assert len(harness.processes["ghoul"]) == 2
    assert harness.processes["http"][0].events == ["terminate", f"wait:{CONFIG.stop_timeout}"]
    assert GhoulPhase.RESTARTING in harness.phases()
    assert max(state.restarts for state in harness.states) == 1


@pytest.mark.unit
def test_restarts_stop_after_the_limit_and_http_keeps_serving() -> None:
    """Stop restarting a Ghoul that keeps crashing, report failure and leave HTTP running."""
    harness = Harness()

    def hook(tick: int) -> None:
        for ghoul in harness.processes["ghoul"]:
            ghoul.code = 1 if ghoul.code is None and tick > 2 else ghoul.code
        harness.stop = tick >= 40

    harness.clock.on_tick = hook

    assert harness.supervisor.run() == 0

    assert len(harness.processes["ghoul"]) == CONFIG.max_restarts + 1
    assert GhoulPhase.FAILED in harness.phases()
    assert harness.processes["http"][0].events[0] == "terminate"


@pytest.mark.unit
def test_old_restarts_fall_out_of_the_window() -> None:
    """Count only recent crashes, so that a rare crash never exhausts the limit."""
    config = replace(CONFIG, max_restarts=1, restart_window=5.0)
    harness = Harness(config)
    crashes = {4, 20, 40}

    def hook(tick: int) -> None:
        if tick in crashes and harness.processes["ghoul"][-1].code is None:
            harness.processes["ghoul"][-1].code = 1
        harness.stop = tick >= 50

    harness.clock.on_tick = hook

    harness.supervisor.run()

    assert GhoulPhase.FAILED not in harness.phases()
    assert len(harness.processes["ghoul"]) == len(crashes) + 1


@pytest.mark.unit
def test_state_is_refreshed_as_a_heartbeat_while_nothing_changes() -> None:
    """Rewrite the state periodically so that a dead supervisor cannot look healthy."""
    harness = Harness()
    harness.clock.on_tick = lambda tick: setattr(harness, "stop", tick >= 30)

    harness.supervisor.run()

    running = [state for state in harness.states if state.phase is GhoulPhase.RUNNING]
    assert len(running) >= 3
    assert running[-1].updated_at - running[0].updated_at >= 2 * CONFIG.heartbeat


@pytest.mark.unit
def test_write_failure_does_not_stop_the_supervisor() -> None:
    """Keep supervising when the state file cannot be written."""
    harness = Harness()

    def refuse(_state: GhoulState) -> None:
        message = "read-only file system"
        raise OSError(message)

    harness.supervisor.write = refuse
    harness.clock.on_tick = lambda tick: setattr(harness, "stop", tick >= 4)

    assert harness.supervisor.run() == 0


@pytest.mark.unit
def test_commands_use_the_litestar_app_factory_and_the_given_listener() -> None:
    """Start HTTP on the given host and port, and the Ghoul with Litestar's queue command."""
    http, ghoul = build_commands(Listener("0.0.0.0", 7200))  # noqa: S104 - A container listens on all addresses.

    assert http[1:] == ["-m", "litestar", "--app", "lychd.app:create_app", "run", "--host", "0.0.0.0", "--port", "7200"]  # noqa: S104
    assert ghoul[1:] == ["-m", "litestar", "--app", "lychd.app:create_app", "queues", "run"]


@pytest.mark.unit
def test_listener_comes_from_the_environment_that_bind_sets() -> None:
    """Take the host and port from LITESTAR_HOST and LITESTAR_PORT, ahead of [server]."""
    environ = {"LITESTAR_HOST": "0.0.0.0", "LITESTAR_PORT": "7134"}  # noqa: S104 - A container listens on all addresses.

    assert resolve_listener(ServerSettings(host="127.0.0.1", port=9000), environ) == ("0.0.0.0", 7134)  # noqa: S104


@pytest.mark.unit
def test_listener_falls_back_to_the_server_settings() -> None:
    """Use [server] host and port for whatever the environment leaves out."""
    settings = ServerSettings(host="127.0.0.2", port=9000)

    assert resolve_listener(settings, {}) == ("127.0.0.2", 9000)
    assert resolve_listener(settings, {"LITESTAR_HOST": "", "LITESTAR_PORT": ""}) == ("127.0.0.2", 9000)
    assert resolve_listener(settings, {"LITESTAR_PORT": "8100"}) == ("127.0.0.2", 8100)


@pytest.mark.unit
def test_listener_reads_the_process_environment_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    """Look at os.environ when no mapping is given."""
    monkeypatch.setenv("LITESTAR_PORT", "8200")
    monkeypatch.delenv("LITESTAR_HOST", raising=False)

    assert resolve_listener(ServerSettings(host="127.0.0.2")) == ("127.0.0.2", 8200)


@pytest.mark.unit
@pytest.mark.parametrize("value", ["http", "0", "65536", "-1", "80.5"])
def test_listener_refuses_a_port_that_is_not_a_port(value: str) -> None:
    """Name the variable and the bad value instead of passing it on to Litestar."""
    with pytest.raises(ValueError, match="LITESTAR_PORT"):
        resolve_listener(ServerSettings(), {"LITESTAR_PORT": value})


@pytest.mark.unit
def test_listener_check_reports_an_open_and_a_closed_port() -> None:
    """Return True for a port with a listener and False once it is closed."""
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        server.listen()
        port = server.getsockname()[1]
        assert listener_check("127.0.0.1", port)()
        assert listener_check("0.0.0.0", port)()  # noqa: S104 - A wildcard host is checked through loopback.

    assert not listener_check("127.0.0.1", port)()
