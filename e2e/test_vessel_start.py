"""Verify Vessel's first start and its failure behaviour with the real image and a real PostgreSQL.

What this test does
-------------------
It follows the start flow of issue #19 from an empty database to a stopped Vessel, in the order an operator
meets it, and checks each promise of the startup contract against real containers. Nothing here is faked: the
image is the one that `make image` builds, the database is PostgreSQL 16, and every check goes through the
same processes and files that a deployment uses.

How it does it
--------------
One PostgreSQL container and one network are shared by all tests in this file, because starting them is the
slow part. The tests are a single flow and run top to bottom, so each one relies on the state that the ones
before it left behind. Run the whole file. Selecting one test on its own is not supported.

1. The `database` fixture starts PostgreSQL and creates the two roles that provisioning creates in a real
   deployment: `lychd_owner`, which owns the database and changes tables, and `lychd_runtime`, which Vessel
   uses. It also creates an empty second database called `fresh`, which stays unmigrated.
2. The `prepared` fixture runs `lychd db prepare` from the Vessel image as `lychd_owner`. The owner's password
   reaches the container as a file mounted at `/run/secrets/lychd_db_owner_password`, like a Podman secret.
3. `test_prepare_grants_the_runtime_role_exactly_what_it_needs` reads the grants back from PostgreSQL. It then
   logs in as `lychd_runtime` and tries to write the version table and to create, alter and drop tables, and it
   expects every attempt to be refused.
4. `test_vessel_becomes_ready_without_the_owner_credential` starts Vessel as `lychd_runtime`. Its password and
   the application key reach the container as files under `/run/secrets`, and no environment variable holds a
   credential. The test waits for `GET /health/ready` to answer 200, and checks that the owner's password is
   absent, that the key file has switched CSRF protection on, and that HTTP and the Ghoul run as two processes.
5. `test_ghoul_runs_a_job_that_the_runtime_role_enqueued` queues the worker probe from inside that container,
   which connects as `lychd_runtime`, and waits for the Ghoul to complete it. This shows that the grants are
   enough for real work, and replaces the old host-side worker test.
6. `test_killed_ghoul_is_restarted_while_http_keeps_serving` kills the Ghoul with SIGKILL, expects readiness to
   report it as not operational, and then expects the supervisor to restart it.
7. `test_stopped_database_fails_readiness_but_not_liveness` stops PostgreSQL. `/health/ready` must answer 503
   and `/health` must still answer 200. It then starts PostgreSQL again and expects readiness to recover.
8. `test_unmigrated_database_stops_vessel_with_a_clear_message` starts a second Vessel against the `fresh`
   database. It must exit with code 1 and print the next step, and the password must not appear in its log.
9. `test_stop_signal_drains_the_ghoul_before_http` stops the first Vessel with SIGTERM. It must exit with code
   0, and the log must show the supervisor's stop request before Granian's shutdown.

Requirements
------------
A Docker-compatible runtime that testcontainers can reach, and the image `localhost/lychd:latest`. With Podman,
point `DOCKER_HOST` at the Podman socket and set `TESTCONTAINERS_RYUK_DISABLED=true`. Set `LYCHD_IMAGE` to test
another image. The file is skipped, not failed, when the image does not exist. Run it with `make test-vessel`.
"""

import json
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from http import HTTPStatus
from pathlib import Path
from secrets import token_hex
from typing import Any

import pytest
from testcontainers.community.postgres import PostgresContainer
from testcontainers.core.container import DockerContainer
from testcontainers.core.network import Network

IMAGE = os.environ.get("LYCD_IMAGE", "localhost/lychd:latest")
PORT = 7134
DATABASE_ALIAS = "db"
OWNER_PASSWORD = token_hex(16)
RUNTIME_PASSWORD = token_hex(16)
APP_KEY = token_hex(16)
OWNER_SECRET = "lychd_db_owner_password"  # noqa: S105 - The name of a secret file, not a password.
RUNTIME_SECRET = "lychd_db_runtime_password"  # noqa: S105 - The name of a secret file, not a password.
APP_KEY_SECRET = "lychd_app_secret_key"  # noqa: S105 - The name of a secret file, not a secret.
QUEUE_TABLES = ("queue_task", "queue_task_event_history", "queue_maintenance", "queue_task_reservation")
VERSION_TABLE = "lychd_db_version"
OK = HTTPStatus.OK
NOT_READY = HTTPStatus.SERVICE_UNAVAILABLE

pytestmark = pytest.mark.container


def wait_until(check: Callable[[], bool], *, timeout: float, message: str) -> None:
    """Poll a condition until it holds, and fail with a message when it does not within the time.

    Args:
        check (Callable[[], bool]): Condition to test. An exception counts as not yet true.
        timeout (float): Seconds to wait.
        message (str): Failure text.
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if check():
                return
        except (OSError, ValueError):
            pass
        time.sleep(0.5)
    pytest.fail(message)


def sql(database: PostgresContainer, statement: str, *, user: str | None = None, password: str | None = None) -> str:
    """Run one statement through psql inside the PostgreSQL container.

    Args:
        database (PostgresContainer): The running database.
        statement (str): SQL to run.
        user (str | None): Role to log in as. Omission uses the superuser.
        password (str | None): Password for that role.

    Returns:
        str: Combined output without surrounding whitespace, including any error text.
    """
    command = ["psql", "-U", user or database.username, "-d", database.dbname, "-tA", "-c", statement]
    if password is not None:
        # Connect over TCP so that the password is checked. The local socket trusts every role.
        command[1:1] = ["-h", "127.0.0.1"]
        command = ["env", f"PGPASSWORD={password}", *command]
    return database.exec(command).output.decode().strip()


@pytest.fixture(scope="module")
def image() -> str:
    """Return the image under test, or skip the file when it has not been built.

    Returns:
        str: Image reference.
    """
    from docker import from_env
    from docker.errors import ImageNotFound

    client = from_env()
    try:
        client.images.get(IMAGE)
    except ImageNotFound:
        pytest.skip(f"Image {IMAGE} does not exist. Build it with `make image`.")
    return IMAGE


@pytest.fixture(scope="module")
def network() -> Iterator[Network]:
    """Create the network on which Vessel reaches PostgreSQL by name.

    Yields:
        Network: A disposable network.
    """
    with Network() as shared:
        yield shared


@pytest.fixture(scope="module")
def database(network: Network) -> Iterator[PostgresContainer]:
    """Start PostgreSQL with the roles and databases that provisioning creates.

    Args:
        network (Network): Network shared with Vessel.

    Yields:
        PostgresContainer: Running database named `lychd`, owned by `lychd_owner`.
    """
    container = (
        PostgresContainer("docker.io/library/postgres:16", password=token_hex(16), dbname="lychd", driver="asyncpg")
        .with_network(network)
        .with_network_aliases(DATABASE_ALIAS)
    )
    with container as running:
        for statement in (
            f"CREATE ROLE lychd_owner LOGIN PASSWORD '{OWNER_PASSWORD}'",
            f"CREATE ROLE lychd_runtime LOGIN PASSWORD '{RUNTIME_PASSWORD}'",
            "ALTER DATABASE lychd OWNER TO lychd_owner",
            "CREATE DATABASE fresh OWNER lychd_owner",
        ):
            assert "ERROR" not in sql(running, statement), statement
        yield running


def secret_file(directory: Path, name: str, value: str) -> Path:
    """Write one secret file the way Podman would mount it.

    Args:
        directory (Path): Folder for the file.
        name (str): File name, which is also the secret's name.
        value (str): Throwaway credential.

    Returns:
        Path: The file.
    """
    path = directory / name
    path.write_text(value, encoding="utf-8")
    # The image runs as a numeric user that the host user cannot be. These files hold throwaway values.
    path.chmod(0o644)
    return path


def runtime_environment(database_name: str) -> dict[str, str]:
    """Build the settings that Vessel receives as the runtime role. No credential is among them.

    Args:
        database_name (str): Database that Vessel connects to.

    Returns:
        dict[str, str]: Environment for the container. It names the role and the file that holds its password.
    """
    return {
        # lychd bind sets these two in Vessel's unit. Litestar reads them, and the supervisor does too.
        "LITESTAR_HOST": "0.0.0.0",  # noqa: S104 - A container listens on every address, and the port is published separately.
        "LITESTAR_PORT": str(PORT),
        "SERVER__DATABASE__PROFILE": "postgres",
        "SERVER__DATABASE__HOST": DATABASE_ALIAS,
        "SERVER__DATABASE__USER": "lychd_runtime",
        "SERVER__DATABASE__DATABASE": database_name,
        "SERVER__DATABASE__PASSWORD_SECRET": RUNTIME_SECRET,
    }


def vessel_container(image: str, network: Network, database_name: str, secrets: list[Path]) -> DockerContainer:
    """Create, without starting, a Vessel container that runs as the runtime role.

    Args:
        image (str): Image under test.
        network (Network): Network shared with PostgreSQL.
        database_name (str): Database that Vessel connects to.
        secrets (list[Path]): Secret files to mount under `/run/secrets` by their own names.

    Returns:
        DockerContainer: Container with the HTTP port published and the secret files mounted.
    """
    container = DockerContainer(image).with_network(network).with_exposed_ports(PORT)
    for key, value in runtime_environment(database_name).items():
        container = container.with_env(key, value)
    for path in secrets:
        container = container.with_volume_mapping(str(path), f"/run/secrets/{path.name}", "ro")
    return container


@pytest.fixture(scope="module")
def runtime_secrets(tmp_path_factory: pytest.TempPathFactory) -> list[Path]:
    """Write the two secret files that Vessel's container receives.

    Args:
        tmp_path_factory (pytest.TempPathFactory): Makes the folder for the files.

    Returns:
        list[Path]: The runtime role's password file and the application key file.
    """
    directory = tmp_path_factory.mktemp("runtime-secrets")
    return [secret_file(directory, RUNTIME_SECRET, RUNTIME_PASSWORD), secret_file(directory, APP_KEY_SECRET, APP_KEY)]


@pytest.fixture(scope="module")
def prepared(
    image: str, network: Network, database: PostgresContainer, tmp_path_factory: pytest.TempPathFactory
) -> str:
    """Run `lychd db prepare` as the table owner and return its output.

    Args:
        image (str): Image under test.
        network (Network): Network shared with PostgreSQL.
        database (PostgresContainer): Database with the roles in place. The job needs them to exist first.
        tmp_path_factory (pytest.TempPathFactory): Makes the folder for the owner's secret file.

    Returns:
        str: Output of the job. The job must have exited with code 0.
    """
    secret = secret_file(tmp_path_factory.mktemp("secrets"), OWNER_SECRET, OWNER_PASSWORD)
    job = (
        DockerContainer(image)
        .with_network(network)
        .with_volume_mapping(str(secret), f"/run/secrets/{OWNER_SECRET}", "ro")
        .with_env("SERVER__DATABASE__PROFILE", "postgres")
        .with_env("SERVER__DATABASE__HOST", DATABASE_ALIAS)
        .with_env("SERVER__DATABASE__USER", "lychd_owner")
        .with_env("SERVER__DATABASE__DATABASE", database.dbname)
        .with_env("SERVER__DATABASE__PASSWORD_SECRET", OWNER_SECRET)
        .with_command("lychd db prepare")
    )
    with job as running:
        code = running.get_wrapped_container().wait(timeout=120)["StatusCode"]
        output = logs(running)
    assert code == 0, output
    assert OWNER_PASSWORD not in output
    return output


@pytest.fixture(scope="module")
def vessel(image: str, network: Network, prepared: str, runtime_secrets: list[Path]) -> Iterator[DockerContainer]:
    """Start Vessel as the runtime role on the prepared database.

    Args:
        image (str): Image under test.
        network (Network): Network shared with PostgreSQL.
        prepared (str): Ensures the migration job ran first.
        runtime_secrets (list[Path]): Secret files for the container.

    Yields:
        DockerContainer: Running Vessel, stopped by its own test at the end of the file.
    """
    assert "revision" in prepared
    container = vessel_container(image, network, "lychd", runtime_secrets)
    container.start()
    try:
        yield container
    finally:
        container.stop(force=True)


def get(container: DockerContainer, path: str) -> tuple[int, dict[str, Any]]:
    """Request a path from Vessel through its published port.

    Args:
        container (DockerContainer): Running Vessel.
        path (str): URL path, such as `/health/ready`.

    Returns:
        tuple[int, dict[str, Any]]: Status code and the decoded JSON body.
    """
    url = f"http://{container.get_container_host_ip()}:{container.get_exposed_port(PORT)}{path}"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def cookies_set_by(container: DockerContainer, path: str) -> str:
    """Return the Set-Cookie headers that a GET request to a path receives.

    Args:
        container (DockerContainer): Running Vessel.
        path (str): URL path, such as `/health`.

    Returns:
        str: The headers joined by a line break. Empty when the response sets no cookie.
    """
    url = f"http://{container.get_container_host_ip()}:{container.get_exposed_port(PORT)}{path}"
    with urllib.request.urlopen(url, timeout=10) as response:
        return "\n".join(response.headers.get_all("Set-Cookie") or [])


def logs(container: DockerContainer) -> str:
    """Read a container's output with stdout and stderr in the order they were written.

    Args:
        container (DockerContainer): Container to read, running or exited.

    Returns:
        str: Every line, each with its timestamp in front.
    """
    return container.get_wrapped_container().logs(stdout=True, stderr=True, timestamps=True).decode()


def failed_checks(body: dict[str, Any]) -> list[str]:
    """List the names of the readiness checks that failed.

    Args:
        body (dict[str, Any]): Decoded readiness response.

    Returns:
        list[str]: Names of failed checks, from the 503 `checks` extension.
    """
    return [check["name"] for check in body.get("checks", []) if not check["ok"]]


def wait_ready(container: DockerContainer, *, timeout: float = 90) -> None:
    """Wait until `/health/ready` answers 200.

    Args:
        container (DockerContainer): Running Vessel.
        timeout (float): Seconds to wait.
    """
    wait_until(lambda: get(container, "/health/ready")[0] == OK, timeout=timeout, message="Vessel never became ready.")


def test_prepare_grants_the_runtime_role_exactly_what_it_needs(database: PostgresContainer, prepared: str) -> None:
    """Grant row rights on the queue tables, read-only on the version table, and nothing over the schema.

    Args:
        database (PostgresContainer): Running database.
        prepared (str): Output of the migration job.
    """
    assert "0001_queue_tables" in prepared
    grants = sql(
        database,
        "SELECT table_name || ':' || string_agg(privilege_type, ',' ORDER BY privilege_type) "
        "FROM information_schema.role_table_grants WHERE grantee = 'lychd_runtime' GROUP BY table_name",
    ).splitlines()
    assert sorted(grants) == sorted(
        [f"{table}:DELETE,INSERT,SELECT,UPDATE" for table in QUEUE_TABLES] + [f"{VERSION_TABLE}:SELECT"]
    )

    def as_runtime(statement: str) -> str:
        return sql(database, statement, user="lychd_runtime", password=RUNTIME_PASSWORD)

    for refused in (
        f"INSERT INTO {VERSION_TABLE} VALUES ('x')",  # noqa: S608 - A constant table name.
        f"UPDATE {VERSION_TABLE} SET version_num = 'x'",  # noqa: S608 - A constant table name.
        f"DELETE FROM {VERSION_TABLE}",  # noqa: S608 - A constant table name.
        "CREATE TABLE intruder (a int)",
        "ALTER TABLE queue_task ADD COLUMN extra int",
        "DROP TABLE queue_task",
    ):
        assert "ERROR" in as_runtime(refused), refused
    assert as_runtime(f"SELECT version_num FROM {VERSION_TABLE}") == "0001_queue_tables"  # noqa: S608 - A constant table name.
    assert as_runtime("SELECT count(*) FROM queue_task") == "0"


def test_vessel_becomes_ready_without_the_owner_credential(vessel: DockerContainer) -> None:
    """Report ready with every check passing, while Vessel holds no owner secret and runs two processes.

    Args:
        vessel (DockerContainer): Running Vessel.
    """
    wait_ready(vessel)
    status, body = get(vessel, "/health/ready")
    assert status == OK
    assert {check["name"]: check["ok"] for check in body["checks"]} == {"database": True, "schema": True, "ghoul": True}

    assert sorted(vessel.exec(["ls", "/run/secrets"]).output.decode().split()) == [APP_KEY_SECRET, RUNTIME_SECRET]
    assert OWNER_SECRET not in vessel.exec(["ls", "/run/secrets"]).output.decode()
    environment = vessel.exec(["env"]).output.decode()
    assert RUNTIME_PASSWORD not in environment
    assert APP_KEY not in environment
    # The application key file switches CSRF protection on, which starts by handing out its cookie.
    assert "csrftoken=" in cookies_set_by(vessel, "/health")
    processes = vessel.exec(
        [
            "python",
            "-c",
            "import glob;print(*(open(p,'rb').read().replace(b'\\0',b' ').decode() for p in glob.glob('/proc/[0-9]*/cmdline')),sep='\\n')",
        ]
    ).output.decode()
    assert "litestar --app lychd.app:create_app run" in processes
    assert "litestar --app lychd.app:create_app queues run" in processes


PROBE = ["python", "-m", "litestar", "--app", "lychd.app:create_app", "worker-probe"]


def test_ghoul_runs_a_job_that_the_runtime_role_enqueued(vessel: DockerContainer) -> None:
    """Queue the worker probe as `lychd_runtime` and wait for the Ghoul to complete it.

    Args:
        vessel (DockerContainer): Running Vessel.
    """
    wait_ready(vessel)
    queued = vessel.exec(PROBE)
    assert queued.exit_code == 0, queued.output.decode()
    task_id = queued.output.decode().strip().splitlines()[-1]

    def completed() -> bool:
        record = json.loads(vessel.exec([*PROBE, task_id]).output.decode().strip().splitlines()[-1])
        assert record["status"] in {"pending", "running", "completed"}, record
        return record["status"] == "completed"

    wait_until(completed, timeout=60, message="The Ghoul did not complete the probe job.")


KILL_GHOUL = """
import os, signal
for entry in os.listdir('/proc'):
    if entry.isdigit() and b'queues' in open(f'/proc/{entry}/cmdline', 'rb').read() and int(entry) != os.getpid():
        os.kill(int(entry), signal.SIGKILL)
        print(entry)
"""


def test_killed_ghoul_is_restarted_while_http_keeps_serving(vessel: DockerContainer) -> None:
    """Show the dead Ghoul as not operational, restart it, and keep answering `/health` throughout.

    Args:
        vessel (DockerContainer): Running Vessel.
    """
    wait_ready(vessel)
    killed = vessel.exec(["python", "-c", KILL_GHOUL]).output.decode().split()
    assert killed

    def not_operational() -> bool:
        status, body = get(vessel, "/health/ready")
        assert get(vessel, "/health")[0] == OK
        return status == NOT_READY and failed_checks(body) == ["ghoul"]

    wait_until(not_operational, timeout=10, message="Readiness never reported the dead Ghoul.")
    wait_ready(vessel, timeout=30)
    assert "The Ghoul ended with code -9" in logs(vessel)


def test_stopped_database_fails_readiness_but_not_liveness(
    vessel: DockerContainer, database: PostgresContainer
) -> None:
    """Answer 503 on readiness and 200 on liveness without a database, and recover when it returns.

    Args:
        vessel (DockerContainer): Running Vessel.
        database (PostgresContainer): Running database, stopped and started again by this test.
    """
    wait_ready(vessel)
    wrapped = database.get_wrapped_container()
    wrapped.stop(timeout=5)
    try:
        wait_until(
            lambda: (
                get(vessel, "/health/ready")[0] == NOT_READY
                and "database" in failed_checks(get(vessel, "/health/ready")[1])
            ),
            timeout=30,
            message="Readiness did not report the stopped database.",
        )
        assert get(vessel, "/health")[0] == OK
        assert "Uncaught exception" not in logs(vessel), "A 503 from readiness must not be logged as an error."
    finally:
        wrapped.start()
    wait_until(
        lambda: database.exec(["pg_isready", "-U", database.username, "-d", database.dbname]).exit_code == 0,
        timeout=60,
        message="PostgreSQL did not restart.",
    )
    wait_ready(vessel, timeout=60)


def test_unmigrated_database_stops_vessel_with_a_clear_message(
    image: str, network: Network, database: PostgresContainer, runtime_secrets: list[Path]
) -> None:
    """Refuse to serve on a database without a revision, name the next step, and leak no password.

    Args:
        image (str): Image under test.
        network (Network): Network shared with PostgreSQL.
        database (PostgresContainer): Running database that holds the empty `fresh` database.
        runtime_secrets (list[Path]): Secret files for the container.
    """
    assert database is not None
    container = vessel_container(image, network, "fresh", runtime_secrets)
    with container as running:
        code = running.get_wrapped_container().wait(timeout=120)["StatusCode"]
        output = logs(running)
    assert code == 1, output
    assert "has not been migrated" in output
    assert "lychd db prepare" in output
    assert RUNTIME_PASSWORD not in output
    assert OWNER_PASSWORD not in output
    assert APP_KEY not in output


def test_stop_signal_drains_the_ghoul_before_http(vessel: DockerContainer) -> None:
    """Exit with code 0, and show the supervisor's stop request before Granian's shutdown.

    Args:
        vessel (DockerContainer): Running Vessel, which this test stops.
    """
    wait_ready(vessel)
    wrapped = vessel.get_wrapped_container()
    wrapped.stop(timeout=60)
    wrapped.reload()
    assert wrapped.attrs["State"]["ExitCode"] == 0
    output = logs(vessel)
    assert "Stop requested. Draining the Ghoul, then stopping HTTP." in output
    assert output.index("Stop requested") < output.index("Granian shutdown completed")
    assert "ignored the stop request" not in output, "A clean stop must not need a kill."
