"""Supervise Vessel's HTTP process and its Ghoul inside one container.

The container's command is ``python -m lychd.runtime``. It starts HTTP, waits until the listener accepts
connections, and only then starts the Ghoul as a separate process. A crashed Ghoul is restarted a limited
number of times while HTTP keeps serving. The supervisor never migrates the database and never reads a
credential. It records the Ghoul's state in a file that ``GET /health/ready`` reads.
"""

from __future__ import annotations

import logging
import os
import signal
import socket
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, NamedTuple, Protocol

from lychd.server.ghoul_state import GhoulPhase, GhoulState, write_state

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from lychd.config.server import ServerSettings

APP_FACTORY: Final = "lychd.app:create_app"
LOGGER: Final = logging.getLogger("lychd.runtime")
HOST_VARIABLE: Final = "LITESTAR_HOST"
PORT_VARIABLE: Final = "LITESTAR_PORT"
MAX_PORT: Final = 65535
WILDCARD_HOSTS: Final = frozenset({"0.0.0.0", "::", ""})  # noqa: S104 - Compared with, never bound.


class Process(Protocol):
    """The part of a child process that the supervisor uses."""

    def poll(self) -> int | None:
        """Return the exit code, or None while the process runs."""
        ...

    def terminate(self) -> None:
        """Ask the process to stop."""
        ...

    def kill(self) -> None:
        """Stop the process at once."""
        ...

    def wait(self, timeout: float | None = None) -> int:
        """Wait for the process to exit and return its exit code."""
        ...


class Clock(Protocol):
    """Time source that tests replace so that no test sleeps."""

    def monotonic(self) -> float:
        """Return seconds on a clock that never goes back."""
        ...

    def time(self) -> float:
        """Return the Unix time."""
        ...

    def sleep(self, seconds: float) -> None:
        """Wait."""
        ...


class SystemClock:
    """The real clock."""

    def monotonic(self) -> float:
        """Return seconds on a clock that never goes back.

        Returns:
            float: Monotonic seconds.
        """
        return time.monotonic()

    def time(self) -> float:
        """Return the Unix time.

        Returns:
            float: Seconds since the epoch.
        """
        return time.time()

    def sleep(self, seconds: float) -> None:
        """Wait.

        Args:
            seconds (float): How long to wait.
        """
        time.sleep(seconds)


@dataclass(frozen=True, slots=True)
class SupervisorConfig:
    """Commands and limits for one supervised Vessel.

    Attributes:
        http_command (Sequence[str]): Command that serves HTTP.
        ghoul_command (Sequence[str]): Command that runs the Ghoul.
        listener_timeout (float): Seconds to wait for HTTP to accept connections before giving up.
        settle (float): Seconds the Ghoul must stay alive before it counts as running.
        tick (float): Seconds between checks.
        heartbeat (float): Seconds between state refreshes while nothing changes.
        max_restarts (int): Ghoul restarts allowed inside the window before the supervisor stops trying.
        restart_window (float): Seconds over which restarts are counted.
        backoff_initial (float): Seconds to wait before the first restart. It doubles for each further restart.
        backoff_max (float): Longest wait between restarts.
        drain_timeout (float): Seconds the Ghoul gets to finish its jobs after a stop request.
        stop_timeout (float): Seconds HTTP gets to stop after a stop request.
    """

    http_command: Sequence[str]
    ghoul_command: Sequence[str]
    listener_timeout: float = 60.0
    settle: float = 2.0
    tick: float = 0.5
    heartbeat: float = 5.0
    max_restarts: int = 5
    restart_window: float = 300.0
    backoff_initial: float = 1.0
    backoff_max: float = 30.0
    drain_timeout: float = 30.0
    stop_timeout: float = 10.0


class Supervisor:
    """Run HTTP and the Ghoul, restart the Ghoul within limits and stop both in order."""

    def __init__(
        self,
        config: SupervisorConfig,
        *,
        launch: Callable[[Sequence[str]], Process],
        listener_ready: Callable[[], bool],
        write: Callable[[GhoulState], None] = write_state,
        clock: Clock | None = None,
        stop_requested: Callable[[], bool],
    ) -> None:
        """Store the collaborators.

        Args:
            config (SupervisorConfig): Commands and limits.
            launch (Callable[[Sequence[str]], Process]): Starts a child process.
            listener_ready (Callable[[], bool]): Whether HTTP accepts connections.
            write (Callable[[GhoulState], None]): Records the Ghoul's state.
            clock (Clock | None): Time source. Omission uses the real clock.
            stop_requested (Callable[[], bool]): Whether the container asked the supervisor to stop.
        """
        self.config = config
        self.launch = launch
        self.listener_ready = listener_ready
        self.write = write
        self.clock = clock or SystemClock()
        self.stop_requested = stop_requested
        self.restarts = 0
        self._phase = GhoulPhase.STARTING
        self._last_write = float("-inf")
        self._last_phase: GhoulPhase | None = None

    def run(self) -> int:  # noqa: C901, PLR0912 - One loop keeps the order of the checks visible.
        """Supervise until a stop is requested or HTTP ends.

        Returns:
            int: 0 after a requested stop. Otherwise the code with which HTTP ended, or 1 when HTTP never
                accepted connections or ended with code 0 on its own.
        """
        config = self.config
        http = self.launch(config.http_command)
        ghoul: Process | None = None
        listening = False
        listener_deadline = self.clock.monotonic() + config.listener_timeout
        started_at = 0.0
        next_start = 0.0
        history: deque[float] = deque()
        self._publish(GhoulPhase.STARTING)

        while True:
            now = self.clock.monotonic()
            if self.stop_requested():
                self._shutdown(ghoul, http)
                return 0
            code = http.poll()
            if code is not None:
                LOGGER.error("HTTP ended with code %s. Stopping.", code)
                self._publish(GhoulPhase.FAILED, force=True)
                self._stop(ghoul, config.drain_timeout)
                return code or 1

            if not listening:
                if self.listener_ready():
                    listening = True
                    LOGGER.info("HTTP accepts connections. Starting the Ghoul.")
                elif now > listener_deadline:
                    LOGGER.error("HTTP did not accept connections within %s seconds.", config.listener_timeout)
                    self._publish(GhoulPhase.FAILED, force=True)
                    self._stop(http, config.stop_timeout)
                    return 1
            if listening and ghoul is None and self._phase is not GhoulPhase.FAILED and now >= next_start:
                ghoul = self.launch(config.ghoul_command)
                started_at = now
            elif ghoul is not None:
                code = ghoul.poll()
                if code is not None:
                    ghoul = None
                    history.append(now)
                    while history and now - history[0] > config.restart_window:
                        history.popleft()
                    self.restarts += 1
                    if len(history) > config.max_restarts:
                        LOGGER.error("The Ghoul ended with code %s too often. HTTP keeps serving.", code)
                        self._publish(GhoulPhase.FAILED, force=True)
                    else:
                        wait = min(config.backoff_initial * 2 ** (len(history) - 1), config.backoff_max)
                        next_start = now + wait
                        LOGGER.warning("The Ghoul ended with code %s. Restarting in %.1f seconds.", code, wait)
                        self._publish(GhoulPhase.RESTARTING, force=True)
                elif self._phase is not GhoulPhase.RUNNING and now - started_at >= config.settle:
                    self._publish(GhoulPhase.RUNNING, force=True)
            self._publish(self._phase)
            self.clock.sleep(config.tick)

    def _publish(self, phase: GhoulPhase, *, force: bool = False) -> None:
        """Record the state when it changed or when the heartbeat is due.

        Args:
            phase (GhoulPhase): Phase to record.
            force (bool): Write even when nothing is due.
        """
        now = self.clock.monotonic()
        if not force and phase is self._last_phase and now - self._last_write < self.config.heartbeat:
            return
        self._phase = phase
        self._last_phase = phase
        self._last_write = now
        try:
            self.write(GhoulState(phase, updated_at=self.clock.time(), restarts=self.restarts))
        except OSError:
            LOGGER.exception("The Ghoul state could not be written. Readiness will report it as not operational.")

    def _shutdown(self, ghoul: Process | None, http: Process) -> None:
        """Stop the Ghoul first so that it can finish its jobs, then HTTP.

        Args:
            ghoul (Process | None): The running Ghoul, if any.
            http (Process): The HTTP process.
        """
        LOGGER.info("Stop requested. Draining the Ghoul, then stopping HTTP.")
        self._publish(GhoulPhase.STOPPING, force=True)
        self._stop(ghoul, self.config.drain_timeout)
        self._stop(http, self.config.stop_timeout)

    @staticmethod
    def _stop(process: Process | None, timeout: float) -> None:
        """Ask a process to stop and kill it if it does not exit in time.

        Args:
            process (Process | None): Process to stop, or None.
            timeout (float): Seconds to wait before the process is killed.
        """
        if process is None or process.poll() is not None:
            return
        process.terminate()
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            LOGGER.warning("A process ignored the stop request for %s seconds. Killing it.", timeout)
            process.kill()
            process.wait()


class Listener(NamedTuple):
    """The address that Vessel's HTTP process listens on."""

    host: str
    port: int


def resolve_listener(settings: ServerSettings, environ: Mapping[str, str] | None = None) -> Listener:
    """Choose the listener from the environment first and from the server settings second.

    lychd bind sets LITESTAR_HOST and LITESTAR_PORT in Vessel's container, because Litestar's run command
    reads them and the container must listen on every interface. A Vessel started some other way falls back
    to [server] host and port. The same answer is used to start HTTP and to check that it is up.

    Args:
        settings (ServerSettings): Fallback host and port.
        environ (Mapping[str, str] | None): Environment to read. None means the process environment.

    Returns:
        Listener: Host and port for HTTP.

    Raises:
        ValueError: LITESTAR_PORT is not a port number.
    """
    environ = os.environ if environ is None else environ
    host = environ.get(HOST_VARIABLE) or settings.host
    raw_port = environ.get(PORT_VARIABLE)
    if not raw_port:
        return Listener(host, settings.port)
    try:
        port = int(raw_port)
    except ValueError:
        port = 0
    if not 1 <= port <= MAX_PORT:
        message = f"{PORT_VARIABLE} must be a port number from 1 to {MAX_PORT}, not {raw_port!r}."
        raise ValueError(message)
    return Listener(host, port)


def build_commands(listener: Listener) -> tuple[list[str], list[str]]:
    """Build the commands for HTTP and for the Ghoul.

    Args:
        listener (Listener): Host and port for HTTP.

    Returns:
        tuple[list[str], list[str]]: The HTTP command and the Ghoul command.
    """
    base = [sys.executable, "-m", "litestar", "--app", APP_FACTORY]
    http = [*base, "run", "--host", listener.host, "--port", str(listener.port)]
    return http, [*base, "queues", "run"]


def listener_check(host: str, port: int) -> Callable[[], bool]:
    """Create a function that reports whether something accepts connections on the listener.

    Args:
        host (str): Host Vessel listens on. A wildcard address is checked through loopback.
        port (int): Port Vessel listens on.

    Returns:
        Callable[[], bool]: Function that opens and closes one connection.
    """
    target = "127.0.0.1" if host in WILDCARD_HOSTS else host

    def check() -> bool:
        try:
            with socket.create_connection((target, port), timeout=1.0):
                return True
        except OSError:
            return False

    return check


def _spawn(command: Sequence[str]) -> Process:
    """Start a child process that inherits this process's environment and output.

    Args:
        command (Sequence[str]): Program and arguments.

    Returns:
        Process: The started process.
    """
    return subprocess.Popen(command)  # noqa: S603 - The command is built from this module's constants and settings.


def main() -> int:
    """Run the supervisor with the current user's settings until the container stops it.

    Returns:
        int: Exit code for the container.
    """
    from lychd.config.settings import get_settings

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        listener = resolve_listener(get_settings().server)
    except ValueError as error:
        LOGGER.error("%s", error)  # noqa: TRY400 - The message is complete and has no secret.
        return 1
    http, ghoul = build_commands(listener)
    stop = threading.Event()

    def request_stop(_signal_number: int, _frame: object) -> None:
        stop.set()

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    supervisor = Supervisor(
        SupervisorConfig(http_command=http, ghoul_command=ghoul),
        launch=_spawn,
        listener_ready=listener_check(listener.host, listener.port),
        stop_requested=stop.is_set,
    )
    return supervisor.run()


if __name__ == "__main__":
    raise SystemExit(main())
