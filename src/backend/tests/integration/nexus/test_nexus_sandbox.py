"""Exercise the Nexus Sandbox HTTP contracts through Vessel's normal routes."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from litestar import Litestar
from litestar.testing import TestClient
from pydantic import SecretStr

from lychd.config.execution import ExecutionSettings
from lychd.config.server import ServerSettings
from lychd.config.settings import LoadedSettings, LychdSettings
from lychd.server.core import AppInit

if TYPE_CHECKING:
    from pathlib import Path

PREFIX = "/nexus/sandbox"
OPERATOR_HEADERS = {"Authorization": "Bearer operator-token"}


@pytest.mark.integration
def test_sandbox_routes_report_settings_and_require_operator(tmp_path: Path) -> None:
    """Keep the preview token scoped to previews and expose only configured state.

    Args:
        tmp_path (Path): Configured library and workspace used in the response.
    """
    settings = ServerSettings()
    settings.web.nexus_operator_token = SecretStr("operator-token")
    settings.web.nexus_read_token = SecretStr("preview-token")
    workspace = LychdSettings(library_sources=[tmp_path / "library"], work_sources=[tmp_path / "work"])
    execution = ExecutionSettings(mode="tomb", allowed_commands=("echo",))
    loaded = LoadedSettings(workspace, datetime.now(UTC))
    with TestClient(Litestar(plugins=[AppInit(settings, paths=lambda: loaded, execution=execution)])) as client:
        for endpoint in (f"{PREFIX}/paths", f"{PREFIX}/paths/browse", f"{PREFIX}/execution", "/nexus/codex"):
            denied = client.get(endpoint, headers={"Authorization": "Bearer preview-token"})
            assert denied.status_code == 401
            assert denied.headers["content-type"] == "application/problem+json"
        paths = client.get(PREFIX + "/paths", headers=OPERATOR_HEADERS)
        assert paths.status_code == 200
        assert paths.headers["cache-control"] == "no-store"
        shared = [entry for entry in paths.json()["entries"] if entry["owner"] == "operator"]
        # Altar reads these names, so they are camel case and leave out what does not apply.
        assert {(entry["resolvedPath"], entry["access"], entry["setting"]) for entry in shared} == {
            (str(tmp_path.resolve() / "library"), "read-only", "library_sources"),
            (str(tmp_path.resolve() / "work"), "read-write", "work_sources"),
        }
        assert all("fixedReason" not in entry for entry in shared)
        view = client.get(PREFIX + "/execution", headers=OPERATOR_HEADERS)
        assert view.status_code == 200
        result = view.json()
        assert result["mode"] == "tomb"
        assert result["sandbox"] == "coffin"
        assert result["launcher"] == "unavailable"
        assert {cmd["name"] for cmd in result["commands"] if cmd["allowed"]} == {"echo"}
        assert all(not cmd["available"] for cmd in result["commands"])


@pytest.mark.integration
def test_picker_lists_metadata_and_maps_input_errors(tmp_path: Path) -> None:
    """List a real directory and report predictable errors for picker input.

    Args:
        tmp_path (Path): Directory exposed to the authorized operator in the test.
    """
    settings = ServerSettings()
    settings.web.nexus_operator_token = SecretStr("operator-token")
    note = tmp_path / "message.txt"
    note.write_text("content", encoding="utf-8")
    (tmp_path / ".hidden").touch()
    with TestClient(Litestar(plugins=[AppInit(settings)])) as client:
        response = client.get(PREFIX + "/paths/browse", params={"path": str(tmp_path)}, headers=OPERATOR_HEADERS)
        assert response.status_code == 200
        assert response.json()["entries"] == [{"name": note.name, "path": str(note), "kind": "file"}]
        for input_path, status in (("relative", 400), (str(note), 400), (str(tmp_path / "missing"), 404)):
            error = client.get(PREFIX + "/paths/browse", params={"path": input_path}, headers=OPERATOR_HEADERS)
            assert error.status_code == status
