"""Verify the starter Codex files that install writes."""

import tomllib
from pathlib import Path

import pytest

from lychd.config.codex import load_codex
from lychd.config.seed import SEEDS, seed_codex
from lychd.config.settings import SettingsDocument

SEEDED = SettingsDocument.model_validate({"server": {"database": {"profile": "postgres"}}})


@pytest.mark.unit
def test_seeded_codex_selects_managed_postgres(tmp_path: Path) -> None:
    """Give only the database profile, so a new installation uses PostgreSQL and no rune is active.

    Args:
        tmp_path (Path): Codex directory.
    """
    assert all(seed_codex(tmp_path).values())

    codex = load_codex(tmp_path)
    assert codex.settings == SEEDED
    assert codex.settings.server.database.model_fields_set == {"profile"}
    assert codex.settings.server.database.uses_connection_fields
    assert codex.runes == {}


@pytest.mark.unit
def test_templates_show_defaults_and_required_settings(tmp_path: Path) -> None:
    """Describe each setting, show its default, and mark the ones that need a value.

    Args:
        tmp_path (Path): Codex directory.
    """
    seed_codex(tmp_path)

    settings = (tmp_path / "lychd.toml").read_text(encoding="utf-8")
    portal = (tmp_path / "runes/animators/portals/portal.toml.example").read_text(encoding="utf-8")
    assert "[server]" in settings
    assert "# port = 7134\n" in settings
    assert '\nprofile = "postgres"\n' in settings
    assert "# Required. Provider that serves the remote API, such as openai.\n# provider_name =\n" in portal


@pytest.mark.unit
def test_uncommenting_every_default_is_valid(tmp_path: Path) -> None:
    """Keep each commented default usable once the operator removes the comment sign.

    Args:
        tmp_path (Path): Codex directory.
    """
    seed_codex(tmp_path)
    lines = (tmp_path / "lychd.toml").read_text(encoding="utf-8").splitlines()
    active = [line.removeprefix("# ") if " = " in line else line for line in lines]

    assert SettingsDocument.model_validate(tomllib.loads("\n".join(active))) == SEEDED


@pytest.mark.unit
def test_rerun_keeps_edits_and_restores_missing_files(tmp_path: Path) -> None:
    """Create only what is missing.

    Args:
        tmp_path (Path): Codex directory.
    """
    seed_codex(tmp_path)
    (tmp_path / "lychd.toml").write_text("[server]\nport = 7200\n", encoding="utf-8")
    example = tmp_path / "runes/animators/portals/portal.toml.example"
    example.unlink()

    created = seed_codex(tmp_path)

    assert [path for path, new in created.items() if new] == [example]
    assert len(created) == len(SEEDS)
    assert load_codex(tmp_path).settings.server.port == 7200
