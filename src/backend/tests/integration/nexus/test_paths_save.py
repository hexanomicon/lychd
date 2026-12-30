"""Share paths through Vessel's HTTP API and check the saved file, the access in force, and each refusal."""

import json
import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import Mock

import pytest
from litestar import Litestar
from litestar.testing import TestClient

from lychd.app import create_app
from lychd.config.settings import CODEX_MODE_VARIABLE
from lychd.system.constants import PATH_POSTGRES_DIR
from lychd.system.paths import get_paths

PATHS = "/nexus/sandbox/paths"
STORED = """\
# My notes stay here.
[lychd]
library_sources = [
    # Manuals
    "{manuals}", # from work
]

[vite]
port = 5199
"""


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Set up a home directory with a writable Codex and one shared folder.

    Args:
        tmp_path (Path): Temporary home directory.
        monkeypatch (pytest.MonkeyPatch): Isolates the installation, tokens and mode from the host.

    Returns:
        Path: The home directory with links resolved, as Vessel reports paths.
    """
    for key in tuple(os.environ):
        if key.startswith(("LYCHD__", "SERVER__", "XDG_")) or key in {"APPDATA", "LOCALAPPDATA"}:
            monkeypatch.delenv(key)
    home = tmp_path.resolve()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv(CODEX_MODE_VARIABLE, "writable")
    monkeypatch.setenv("SERVER__DATABASE__PROFILE", "memory")
    monkeypatch.setenv("SERVER__WEB__NEXUS_OPERATOR_TOKEN", "operator")
    monkeypatch.setenv("SERVER__WEB__NEXUS_READ_TOKEN", "reader")
    # A secret key turns on the CSRF check, which must let these requests through.
    monkeypatch.setenv("SERVER__WEB__SECRET_KEY", "k" * 32)
    for name in ("manuals", "site"):
        (home / name).mkdir()
        (home / name / "note").write_text(name, encoding="utf-8")
    codex = get_paths().config_file
    codex.parent.mkdir(parents=True)
    codex.write_text(STORED.format(manuals=(home / "manuals").as_posix()), encoding="utf-8")
    return home


@contextmanager
def _vessel() -> Generator[TestClient[Litestar]]:
    """Start Vessel with the settings on disk.

    Yields:
        TestClient: HTTP client that carries the operator token.
    """
    with TestClient(create_app()) as client:
        client.headers["Authorization"] = "Bearer operator"
        yield client


def _shared(client: TestClient[Litestar]) -> dict[str, str]:
    """List the operator's paths as Altar sees them.

    Args:
        client (TestClient): Client with the operator token.

    Returns:
        dict[str, str]: Access by name.
    """
    entries = client.get(PATHS).json()["entries"]
    return {entry["name"]: entry["access"] for entry in entries if entry["owner"] == "operator"}


def _preview(client: TestClient[Litestar], file: Path) -> int:
    """Read a file with the preview token.

    Args:
        client (TestClient): Client for the running Vessel.
        file (Path): File to read.

    Returns:
        int: HTTP status of the answer.
    """
    headers = {"Authorization": "Bearer reader"}
    return client.get("/nexus/files", params={"path": str(file)}, headers=headers).status_code


@pytest.mark.integration
def test_shared_path_takes_effect_at_once_and_is_saved(home: Path) -> None:
    """Share, change and withdraw a path without a restart, and keep the operator's own text in the file.

    Args:
        home (Path): Home directory with the folders to share.
    """
    codex = get_paths().config_file
    note = home / "site" / "note"
    with _vessel() as client:
        assert client.get("/nexus/codex").json()["mode"] == "writable"
        assert _preview(client, note) == 403

        assert client.put(PATHS, json={"path": "~/site/", "access": "read-only"}).status_code == 204
        assert _shared(client) == {"manuals": "read-only", "site": "read-only"}
        assert _preview(client, note) == 200

        assert client.put(PATHS, json={"path": str(home / "site"), "access": "read-write"}).status_code == 204
        assert _shared(client) == {"manuals": "read-only", "site": "read-write"}
    text = codex.read_text(encoding="utf-8")
    for kept in ("# My notes stay here.", "# Manuals", "# from work", "port = 5199"):
        assert kept in text

    with _vessel() as client:
        assert _shared(client) == {"manuals": "read-only", "site": "read-write"}
        shared = next(entry for entry in client.get(PATHS).json()["entries"] if entry["name"] == "site")
        for _ in range(2):
            assert client.delete(PATHS, params={"path": shared["resolvedPath"]}).status_code == 204
        assert _shared(client) == {"manuals": "read-only"}
        assert _preview(client, note) == 403

        # One file opens itself, but not its neighbours.
        (home / "site" / "other").touch()
        assert client.put(PATHS, json={"path": str(note), "access": "read-only"}).status_code == 204
        assert (_preview(client, note), _preview(client, home / "site" / "other")) == (200, 403)


@pytest.mark.integration
def test_refused_change_says_why_and_saves_nothing(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Answer each refusal with a readable reason and leave the file as it was.

    Args:
        home (Path): Home directory, which contains LychD's own directories.
        monkeypatch (pytest.MonkeyPatch): Overrides the lists and locks the Codex.
    """
    paths = get_paths()
    codex = paths.config_file
    database = paths.data / PATH_POSTGRES_DIR
    database.mkdir(parents=True)
    before = codex.read_bytes()

    def refuse(path: Path | str, status: int, reason: str, access: str = "read-only") -> None:
        """Ask for a path that Vessel must not share.

        Args:
            path (Path | str): Path to share.
            status (int): Expected HTTP status.
            reason (str): Words that the explanation must contain.
            access (str): Access to ask for.
        """
        answer = client.put(PATHS, json={"path": str(path), "access": access})
        assert (answer.status_code, reason in answer.json()["detail"]) == (status, True), answer.text

    with _vessel() as client:
        assert client.put(PATHS, headers={"Authorization": "Bearer reader"}, json={}).status_code == 401
        assert client.delete(PATHS, headers={"Authorization": ""}, params={"path": "~/manuals"}).status_code == 401
        assert client.put(PATHS, json={"path": "~/site", "access": "closed"}).status_code == 400
        # Vessel cannot mount a path elsewhere yet, so it must not drop the request silently.
        mounted = {"path": "~/site", "access": "read-only", "mountPath": "/site"}
        assert client.put(PATHS, json=mounted).status_code == 400

        refuse("site", 400, "begins with ~")
        refuse(home / "gone", 400, "no file or folder")
        refuse(database, 403, "closed")
        refuse("~", 403, "which LychD keeps closed")
        refuse(paths.config, 403, "sets the access")
        refuse(codex, 403, "read-only", access="read-write")
        assert codex.read_bytes() == before

        monkeypatch.setenv("LYCHD__WORK_SOURCES", "[]")
        refuse("~/site", 409, "environment")
        monkeypatch.delenv("LYCHD__WORK_SOURCES")
        monkeypatch.delenv(CODEX_MODE_VARIABLE)
        refuse("~/site", 409, "The Codex is locked")
        assert client.delete(PATHS, params={"path": "~/manuals"}).status_code == 409
        assert codex.read_bytes() == before


@pytest.mark.integration
def test_edit_by_hand_needs_no_restart(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Follow a valid edit, and keep the last valid settings when the file breaks.

    Args:
        home (Path): Home directory with the folders to share.
        monkeypatch (pytest.MonkeyPatch): Counts the warnings about the broken file.
    """
    codex = get_paths().config_file
    with _vessel() as client:
        shared = json.dumps((home / "site").as_posix())
        codex.write_text(f"[lychd]\nwork_sources = [{shared}]\n", encoding="utf-8")
        assert _shared(client) == {"site": "read-write"}
        assert _preview(client, home / "site" / "note") == 200
        assert _preview(client, home / "manuals" / "note") == 403

        broken = '[lychd]\nwork_sources = ["relative"]\n'
        codex.write_text(broken, encoding="utf-8")
        warning = Mock()
        monkeypatch.setattr("lychd.config.settings._LOGGER.warning", warning)
        assert _shared(client) == _shared(client) == {"site": "read-write"}
        warning.assert_called_once()
        answer = client.put(PATHS, json={"path": "~/manuals", "access": "read-only"})
        assert (answer.status_code, "Correct it on the host" in answer.json()["detail"]) == (409, True)
        assert codex.read_text(encoding="utf-8") == broken

        # Without a file nothing is shared, and the next save creates it.
        codex.unlink()
        assert _shared(client) == {}
        assert client.put(PATHS, json={"path": "~/manuals", "access": "read-only"}).status_code == 204
        assert _shared(client) == {"manuals": "read-only"}
