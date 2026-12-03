"""Postgres + pgvector in a container (Podman or Docker).

Only plain commands both engines share are used. Everything LychD creates is named
`lychd-*` and labelled `app=lychd`, so `lychd uninstall` can find and remove it.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from lychd.config.constants import DB_NAME, DB_USER, HOST, PG_IMAGE

LABEL = "app=lychd"
CONTAINER = "lychd-postgres"
VOLUME = "lychd-pgdata"
ENGINES = ("podman", "docker")


class ContainerError(RuntimeError):
    pass


def _start_hint(name: str) -> str:
    if name == "podman":
        return "podman machine start" if sys.platform in ("darwin", "win32") else "systemctl --user start podman.socket"
    return "start Docker Desktop" if sys.platform in ("darwin", "win32") else "sudo systemctl start docker"


def find_engine() -> str:
    """Return the path of a running container engine (LYCHD_CONTAINER_ENGINE wins)."""
    forced = os.environ.get("LYCHD_CONTAINER_ENGINE")
    names = (forced,) if forced else ENGINES
    problems = []
    for name in names:
        exe = shutil.which(name)
        if not exe:
            problems.append(f"  - {name}: not installed")
            continue
        try:
            ok = subprocess.run([exe, "info"], capture_output=True, timeout=30).returncode == 0
        except subprocess.TimeoutExpired:
            ok = False
        if ok:
            return exe
        problems.append(f"  - {name}: installed but not running (start it with: {_start_hint(name)})")
    raise ContainerError(
        "LychD runs its database in a container and needs Podman or Docker running.\n" + "\n".join(problems)
    )


def _run(engine: str, *args: str, check: bool = True, timeout: float = 120) -> subprocess.CompletedProcess[str]:
    r = subprocess.run([engine, *args], capture_output=True, text=True, timeout=timeout)
    if check and r.returncode != 0:
        raise ContainerError(f"`{Path(engine).name} {' '.join(args[:2])}` failed: {(r.stderr or r.stdout).strip()}")
    return r


def image_present(engine: str) -> bool:
    return _run(engine, "image", "inspect", PG_IMAGE, check=False).returncode == 0


def pull_image(engine: str) -> None:
    if image_present(engine):
        print("  Postgres image: already pulled")
        return
    print("  Postgres image: pulling (about 170 MB)…")
    r = subprocess.run([engine, "pull", PG_IMAGE], timeout=1800)
    if r.returncode != 0:
        raise ContainerError("Pulling the Postgres image failed (see output above).")
    print("  Postgres image: pulled")


def container_exists(engine: str) -> bool:
    return _run(engine, "container", "inspect", CONTAINER, check=False).returncode == 0


def volume_exists(engine: str) -> bool:
    return _run(engine, "volume", "inspect", VOLUME, check=False).returncode == 0


def start_postgres(engine: str, password: str, port: int) -> None:
    if not image_present(engine):
        raise ContainerError("The Postgres image is missing. Run `lychd setup` first.")
    if not volume_exists(engine):
        _run(engine, "volume", "create", "--label", LABEL, VOLUME)
    # Not --rm: stop_postgres saves the log (including the shutdown lines) before removing it.
    _run(
        engine, "run", "-d",
        "--name", CONTAINER,
        "--label", LABEL,
        "-p", f"{HOST}:{port}:5432",  # published on this machine's loopback only
        "-v", f"{VOLUME}:/var/lib/postgresql",  # pg18 images keep data under /var/lib/postgresql/18
        "-e", f"POSTGRES_USER={DB_USER}",
        "-e", f"POSTGRES_DB={DB_NAME}",
        "-e", f"POSTGRES_PASSWORD={password}",
        PG_IMAGE,
    )  # fmt: skip


def wait_ready(engine: str, timeout: float = 60) -> None:
    """Wait until Postgres accepts TCP connections inside the container.

    Checking TCP (not the Unix socket) skips the temporary server the image's entrypoint
    runs while it initialises a new database.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not container_running(engine):
            raise ContainerError("The Postgres container exited during startup. See logs/postgres.log.")
        r = _run(engine, "exec", CONTAINER, "pg_isready", "-h", "127.0.0.1", "-U", DB_USER, "-d", DB_NAME, check=False)
        if r.returncode == 0:
            return
        time.sleep(0.5)
    raise ContainerError(f"Postgres was not ready after {timeout:.0f} s. See logs/postgres.log.")


def container_running(engine: str) -> bool:
    r = _run(engine, "container", "inspect", CONTAINER, "--format", "{{.State.Running}}", check=False)
    return r.returncode == 0 and r.stdout.strip().lower() == "true"


def save_logs(engine: str, dest: Path) -> None:
    r = _run(engine, "logs", CONTAINER, check=False)
    if r.returncode == 0:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(r.stdout + r.stderr)


def stop_postgres(engine: str, log_path: Path | None = None) -> None:
    """Stop Postgres cleanly, save its log, then remove the container. The data stays in
    the volume."""
    if not container_exists(engine):
        return
    _run(engine, "stop", "-t", "30", CONTAINER, check=False, timeout=60)
    if log_path:
        save_logs(engine, log_path)
    _run(engine, "rm", "-f", CONTAINER, check=False)


def image_size(engine: str) -> int | None:
    r = _run(engine, "image", "inspect", PG_IMAGE, "--format", "{{.Size}}", check=False)
    try:
        return int(r.stdout.strip()) if r.returncode == 0 else None
    except ValueError:
        return None


def volume_size(engine: str) -> int | None:
    """Bytes used by the database volume, measured with a throwaway read-only container."""
    if not volume_exists(engine) or not image_present(engine):
        return None
    r = _run(
        engine, "run", "--rm", "--label", LABEL, "-v", f"{VOLUME}:/data:ro",
        "--entrypoint", "du", PG_IMAGE, "-sk", "/data",
        check=False,
    )  # fmt: skip
    try:
        return int(r.stdout.split()[0]) * 1024 if r.returncode == 0 else None
    except (IndexError, ValueError):
        return None


def remove_all(engine: str) -> list[str]:
    """Remove every container and volume labelled app=lychd, and the Postgres image."""
    removed = []
    ids = _run(engine, "ps", "-aq", "--filter", f"label={LABEL}", check=False).stdout.split()
    if ids:
        _run(engine, "rm", "-f", *ids, check=False)
        removed.append(f"{len(ids)} container(s)")
    vols = _run(engine, "volume", "ls", "-q", "--filter", f"label={LABEL}", check=False).stdout.split()
    if vols:
        _run(engine, "volume", "rm", "-f", *vols, check=False)
        removed.append("volume " + ", ".join(vols))
    if image_present(engine):
        _run(engine, "rmi", PG_IMAGE, check=False)
        removed.append("Postgres image")
    return removed
