"""Start, watch and stop native child processes. The only OS-specific code in LychD."""

from __future__ import annotations

import json
import os
import signal
import socket
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import IO

import httpx

from lychd.config.constants import HOST


@dataclass
class Child:
    name: str
    popen: subprocess.Popen
    log_path: Path
    log_file: IO[bytes]


def spawn(name: str, args: list[str], log_path: Path) -> Child:
    """Start a process with output to a log file, in its own process group so that
    Ctrl-C reaches only the launcher, which then stops children in order."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = log_path.open("ab")
    log.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} {' '.join(args)}\n".encode())
    log.flush()
    kwargs: dict = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    popen = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, **kwargs)
    return Child(name, popen, log_path, log)


def tail(path: Path, lines: int = 15) -> str:
    try:
        return "\n".join(path.read_text(errors="replace").splitlines()[-lines:])
    except OSError:
        return "(no log)"


def wait_healthy(child: Child, url: str, timeout: float) -> None:
    """Poll url until it returns 200. Fail early if the process exits."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if child.popen.poll() is not None:
            raise RuntimeError(
                f"{child.name} exited during startup (code {child.popen.returncode}). "
                f"Last lines of {child.log_path}:\n{tail(child.log_path)}"
            )
        try:
            if httpx.get(url, timeout=2).status_code == 200:
                return
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"{child.name} was not ready after {timeout:.0f} s. See {child.log_path}")


def stop(child: Child, timeout: float = 10) -> None:
    if child.popen.poll() is None:
        child.popen.terminate()
        try:
            child.popen.wait(timeout)
        except subprocess.TimeoutExpired:
            child.popen.kill()
            child.popen.wait(5)
    child.log_file.close()


def port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, port)) == 0


def pid_alive(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes

        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return code.value == 259  # STILL_ACTIVE
    try:
        os.kill(pid, 0)  # signal 0 only checks; never use this on Windows (it would kill)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def terminate_pid(pid: int, timeout: float = 10) -> None:
    if not pid_alive(pid):
        return
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        return
    os.kill(pid, signal.SIGTERM)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and pid_alive(pid):
        time.sleep(0.2)
    if pid_alive(pid):
        os.kill(pid, signal.SIGKILL)


# --- pids.json: what's running, so a crashed launcher can be cleaned up ----------------


def read_pids(path: Path) -> dict[str, dict]:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def write_pids(path: Path, entries: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, indent=2))


def clear_pids(path: Path) -> None:
    path.unlink(missing_ok=True)


def cleanup_stale(path: Path) -> list[str]:
    """Stop processes recorded by a launcher that didn't shut down cleanly.

    A recorded process is only stopped if it's alive *and* still holds its port, so a
    PID reused by an unrelated program is left alone.
    """
    stopped = []
    for name, entry in read_pids(path).items():
        pid, port = entry.get("pid"), entry.get("port")
        if name == "launcher" or not pid:
            continue
        if pid_alive(pid) and (port is None or port_in_use(port)):
            terminate_pid(pid)
            stopped.append(name)
    return stopped
