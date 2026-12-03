"""`lychd setup`, `lychd start` and `lychd stop`.

start: Postgres container → migrations → embedding + chat llama-servers → API.
Ctrl-C (or `lychd stop`) shuts everything down in reverse order.
"""

from __future__ import annotations

import asyncio
import os
import signal
from dataclasses import asdict
from pathlib import Path

import httpx

from lychd.config import settings
from lychd.config.constants import HOST
from lychd.db import postgres
from lychd.domain.models import catalog, llm, runtime
from lychd.system.services import container, credentials, procs


def setup() -> int:
    """Download everything LychD needs into LYCHD_HOME (and the Postgres image). Idempotent."""
    p = settings.paths()
    p.ensure()
    print(f"Setting up LychD in {p.home}")
    runtime.install(p)
    for spec in (catalog.EMBED, catalog.CHAT):
        catalog.pull(spec, p)
    engine = container.find_engine()
    container.pull_image(engine)
    credentials.pg_password(p)
    print("\nSetup complete. Start LychD with: lychd start")
    return 0


def _embed_args(exe: Path, p: settings.Paths, port: int) -> list[str]:
    return [
        str(exe), "-m", str(catalog.EMBED.path(p)), "--alias", "lychd-embed",
        "--host", HOST, "--port", str(port),
        "--embedding", "--pooling", "last", "--embd-normalize", "2",
        "-c", "2048", "-b", "2048", "-ub", "2048", "-np", "1",
        "-cram", "0",  # no prompt cache needed for embeddings (default is up to 8 GiB)
        "--offline", "--no-webui",
    ]  # fmt: skip


def _chat_args(exe: Path, p: settings.Paths, port: int) -> list[str]:
    return [
        str(exe), "-m", str(catalog.CHAT.path(p)), "--alias", "lychd-chat",
        "--host", HOST, "--port", str(port),
        "-ngl", "99", "-c", "8192", "-np", "1", "--jinja",
        "-cram", "512",  # cap the prompt cache at 512 MiB (default is up to 8 GiB)
        "--offline", "--no-webui",
    ]  # fmt: skip


def lychd_running(port: int) -> bool:
    try:
        r = httpx.get(f"http://{HOST}:{port}/api/health", timeout=2)
        return r.status_code == 200 and r.json().get("app") == "lychd"
    except (httpx.HTTPError, ValueError):
        return False


def _raise_interrupt(signum, frame):  # SIGTERM from `lychd stop` → same path as Ctrl-C
    raise KeyboardInterrupt


def start() -> int:
    p = settings.paths()
    p.ensure()
    ports = settings.ports()

    exe = runtime.find_llama_server(p)
    missing = ([] if exe and exe.exists() else ["llama.cpp runtime"]) + [f"{m.role} model" for m in catalog.missing(p)]
    if missing:
        print(f"Missing: {', '.join(missing)}. Run `lychd setup` first.")
        return 1
    if lychd_running(ports.api):
        print(f"LychD is already running at http://{HOST}:{ports.api}")
        return 0

    engine = container.find_engine()
    stale = procs.cleanup_stale(p.pids)
    if container.container_exists(engine):
        stale.append("database")
        container.stop_postgres(engine, p.logs / "postgres.log")
    if stale:
        print(f"Cleaned up after a previous run that didn't stop properly: {', '.join(stale)}")
    busy = [
        f"  - port {port} ({name}) is used by another program; set {settings.PORT_ENV_VARS[name]} to use a different port"
        for name, port in asdict(ports).items()
        if procs.port_in_use(port)
    ]
    if busy:
        print("Can't start LychD:\n" + "\n".join(busy))
        return 1

    signal.signal(signal.SIGTERM, _raise_interrupt)
    children: list[procs.Child] = []
    postgres_started = False
    code = 0
    try:
        print("Starting the database…")
        container.start_postgres(engine, credentials.pg_password(p), ports.postgres)
        postgres_started = True
        container.wait_ready(engine, timeout=90)
        applied = asyncio.run(postgres.migrate())
        if applied:
            print(f"  database schema updated: {', '.join(applied)}")

        print("Starting the models…")
        embed = procs.spawn("embedding model", _embed_args(exe, p, ports.embed), p.logs / "llama-embed.log")
        children.append(embed)
        chat = procs.spawn("chat model", _chat_args(exe, p, ports.chat), p.logs / "llama-chat.log")
        children.append(chat)
        procs.write_pids(
            p.pids,
            {
                "launcher": {"pid": os.getpid(), "port": ports.api},
                "llama-embed": {"pid": embed.popen.pid, "port": ports.embed},
                "llama-chat": {"pid": chat.popen.pid, "port": ports.chat},
            },
        )
        procs.wait_healthy(embed, f"{llm.embed_url()}/health", timeout=120)
        procs.wait_healthy(chat, f"{llm.chat_url()}/health", timeout=300)

        import uvicorn

        from lychd.app import app

        print(f"\nLychD is running at http://{HOST}:{ports.api}  (Ctrl-C to stop)")
        print(f"Logs: {p.logs}")
        uvicorn.Server(
            uvicorn.Config(app, host=HOST, port=ports.api, log_level="warning", timeout_graceful_shutdown=5)
        ).run()
    except KeyboardInterrupt:
        pass
    except (container.ContainerError, RuntimeError, OSError) as e:
        print(f"\nError: {e}")
        code = 1
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)  # don't let a second Ctrl-C interrupt cleanup
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        print("\nStopping LychD…")
        for child in reversed(children):
            procs.stop(child)
        if postgres_started:
            container.stop_postgres(engine, p.logs / "postgres.log")
        procs.clear_pids(p.pids)
        print("Stopped.")
    return code


def stop() -> int:
    """Stop a running LychD, or clean up after one that crashed."""
    p = settings.paths()
    entries = procs.read_pids(p.pids)
    launcher = entries.get("launcher") or {}
    pid, port = launcher.get("pid"), launcher.get("port")
    if pid and pid != os.getpid() and procs.pid_alive(pid) and (port is None or procs.port_in_use(port)):
        print("Stopping the running LychD…")
        procs.terminate_pid(pid, timeout=60)  # it shuts its children and the database down itself
    stale = procs.cleanup_stale(p.pids)
    try:
        engine = container.find_engine()
        if container.container_exists(engine):
            container.stop_postgres(engine, p.logs / "postgres.log")
            stale.append("database")
    except container.ContainerError:
        pass
    procs.clear_pids(p.pids)
    print("LychD is stopped." + (f" Cleaned up: {', '.join(stale)}." if stale else ""))
    return 0
