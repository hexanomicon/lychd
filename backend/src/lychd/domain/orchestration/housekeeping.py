"""`lychd status` (what's running, disk use) and `lychd uninstall` (remove everything)."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

import httpx

from lychd.config import settings
from lychd.config.constants import HOST, PG_IMAGE
from lychd.db import postgres
from lychd.domain.orchestration import launcher
from lychd.system.services import container

_EXPECTED_HOME_ENTRIES = {"runtime", "models", "secrets", "logs", "run", ".DS_Store"}


def dir_size(path: Path) -> int:
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += (Path(root) / f).lstat().st_size
            except OSError:
                pass
    return total


def fmt_size(n: int | None) -> str:
    if n is None:
        return "unknown"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB", "MB") else f"{n:.1f} {unit}"
        n /= 1000
    return f"{n} B"


def _pretty(path: Path) -> str:
    try:
        return "~/" + str(path.relative_to(Path.home()))
    except ValueError:
        return str(path)


def status() -> int:
    p = settings.paths()
    ports = settings.ports()
    print(f"LychD home: {_pretty(p.home)}")

    try:
        health = httpx.get(f"http://{HOST}:{ports.api}/api/health", timeout=3).json()
    except (httpx.HTTPError, ValueError):
        health = None
    if health and health.get("app") == "lychd":
        parts = ", ".join(f"{k.replace('_', ' ')} {'up' if v else 'DOWN'}" for k, v in health["components"].items())
        print(f"Running: yes, at http://{HOST}:{ports.api} ({parts})")
        if "documents" in health:
            print(f"Indexed: {health['documents']} documents, {health['chunks']} chunks")
    else:
        print("Running: no")

    try:
        engine: str | None = container.find_engine()
    except container.ContainerError:
        engine = None

    rows: list[tuple[str, int | None, str]] = [
        ("llama.cpp runtime", dir_size(p.runtime), _pretty(p.runtime)),
        ("models", dir_size(p.models), _pretty(p.models)),
        ("logs", dir_size(p.logs), _pretty(p.logs)),
    ]
    if engine:
        name = Path(engine).name
        rows.append(("database volume", container.volume_size(engine), f"{container.VOLUME} ({name})"))
        rows.append(("Postgres image", container.image_size(engine), PG_IMAGE.split("@")[0]))
    else:
        rows.append(("database volume", None, "container engine not running"))
    print("\nDisk use:")
    for label, size, where in rows:
        print(f"  {label:<18} {fmt_size(size):>9}   {where}")
    total = sum(s for _, s, _ in rows if s)
    print(f"  {'total':<18} {fmt_size(total):>9}")

    if p.pg_password_file.exists():
        print(f"\nDatabase: {postgres.dsn_for_display()}  (password in {_pretty(p.pg_password_file)})")
    return 0


def uninstall(yes: bool = False) -> int:
    p = settings.paths()
    if p.home.exists():
        unexpected = sorted(e.name for e in p.home.iterdir() if e.name not in _EXPECTED_HOME_ENTRIES)
        if unexpected:
            print(f"Refusing to delete {p.home}: it contains things LychD didn't create: {', '.join(unexpected)}")
            return 1
    try:
        engine: str | None = container.find_engine()
    except container.ContainerError as e:
        engine = None
        print(f"Note: {e}\n")

    items = []
    if p.home.exists():
        items.append(f"{_pretty(p.home)} ({fmt_size(dir_size(p.home))}): llama.cpp runtime, models, logs, database password")
    if engine and container.volume_exists(engine):
        items.append(f"the database volume {container.VOLUME} (everything LychD indexed)")
    if engine and container.image_present(engine):
        items.append("the Postgres image")
    if not engine:
        items.append("(the database volume and Postgres image can't be removed until Podman/Docker is running)")
    if not items:
        print("Nothing to remove: LychD isn't installed.")
        return 0
    print("This permanently deletes:\n" + "\n".join(f"  - {i}" for i in items))
    print("Your own documents are not touched.")
    if not yes and input("\nType 'delete' to continue: ").strip().lower() != "delete":
        print("Cancelled.")
        return 1

    launcher.stop()
    if engine:
        removed = container.remove_all(engine)
        if removed:
            print(f"Removed: {', '.join(removed)}")
    if p.home.exists():
        shutil.rmtree(p.home)
        print(f"Removed: {_pretty(p.home)}")

    engine_name = Path(engine).name.capitalize() if engine else "Podman/Docker"
    print(
        "\nLeft on your machine (LychD didn't install these; remove them yourself if you don't need them):\n"
        "  - the LychD code and its Python environment (backend/.venv)\n"
        f"  - {engine_name}, if you installed it only for LychD\n"
        "  - uv's shared download cache (`uv cache clean`)"
    )
    return 0
