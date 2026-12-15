"""Verify the installed worker CLI against a fresh PostgreSQL container."""

import json
import os
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path
from secrets import token_hex
from uuid import UUID

import pytest
from testcontainers.community.postgres import PostgresContainer


@pytest.fixture
def postgres() -> Iterator[str]:
    """Start an empty database dedicated to this test.

    Yields:
        str: PostgreSQL URL for the container, reachable by the worker and CLI.
    """
    with PostgresContainer("docker.io/library/postgres:16", password=token_hex(16), driver="asyncpg") as database:
        yield database.get_connection_url()


@pytest.mark.container
def test_external_worker_probe(postgres: str, tmp_path: Path) -> None:
    """Migrate an empty database and read the worker's durable receipt after it exits.

    Args:
        postgres (str): URL for the test's disposable PostgreSQL container.
        tmp_path (Path): Isolated configuration directory and worker log location.
    """
    (tmp_path / "lychd.toml").write_text(f"[server.database]\nurl = {json.dumps(postgres)}\n", encoding="utf-8")
    (tmp_path / "lychd_worker_app.py").write_text(
        "from pathlib import Path\n"
        "from lychd.app import create_app\n\n"
        "def app():\n"
        "    return create_app(codex=Path(__file__).parent)\n",
        encoding="utf-8",
    )
    cli = [sys.executable, "-m", "litestar", "--app", "lychd_worker_app:app"]
    env = {**os.environ, "PYTHONPATH": str(tmp_path)}

    def command(*args: str) -> str:
        """Run a separate CLI process and return stdout.

        Args:
            *args (str): Command name and arguments following the app factory.

        Returns:
            str: Command output without a trailing newline.
        """
        return subprocess.run(  # noqa: S603 - The executable and CLI arguments belong to the test.
            [*cli, *args], env=env, text=True, stdout=subprocess.PIPE, timeout=30, check=True
        ).stdout.strip()

    command("database", "upgrade", "--no-prompt")
    task_id = str(UUID(command("worker-probe")))
    assert json.loads(command("worker-probe", task_id)) == {"status": "pending", "result": None}

    worker_log = tmp_path / "worker.log"
    with (
        worker_log.open("w") as log,
        subprocess.Popen([*cli, "queues", "run"], env=env, stdout=log, stderr=subprocess.STDOUT) as worker,  # noqa: S603
    ):
        try:
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                assert worker.poll() is None, worker_log.read_text()
                record = json.loads(command("worker-probe", task_id))
                if record["status"] == "completed":
                    break
                assert record["status"] in {"pending", "running"}, record
                time.sleep(0.1)
            else:
                pytest.fail(f"Worker did not finish in time. {worker_log.read_text()}")
        finally:
            worker.terminate()
            try:
                worker.wait(timeout=10)
            except subprocess.TimeoutExpired:
                worker.kill()

    record = json.loads(command("worker-probe", task_id))
    assert record["status"] == "completed"
    assert record["result"]["task_id"] == task_id
    assert record["result"]["worker_id"]
