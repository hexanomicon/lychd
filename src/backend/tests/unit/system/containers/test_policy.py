"""Verify that the Codex can ask only for what the operator approved."""

import os
from collections.abc import Mapping
from pathlib import Path

import pytest

from lychd.config.codex import Codex
from lychd.config.runes.animation import SoulstoneConfig
from lychd.config.settings import SettingsDocument
from lychd.system.containers.policy import check_policy
from lychd.system.paths import SystemPaths

RUNE = "runes/animators/soulstones/qwen.toml"


@pytest.fixture
def paths(tmp_path: Path) -> SystemPaths:
    """Create an isolated layout with an empty policy folder.

    Args:
        tmp_path (Path): Temporary parent of the layout directories.

    Returns:
        SystemPaths: The isolated layout.
    """
    layout = SystemPaths(tmp_path / "etc" / "lychd", tmp_path / "data", tmp_path / "cache")
    layout.policy_file.parent.mkdir(parents=True)
    return layout


def _codex(settings: Mapping[str, object] | None = None, **rune: object) -> Codex:
    """Build a Codex with at most one Soulstone.

    Args:
        settings (Mapping[str, object] | None): lychd.toml data, or None for defaults.
        **rune (object): Soulstone settings. None adds no Soulstone.

    Returns:
        Codex: The validated configuration.
    """
    runes = {RUNE: SoulstoneConfig.model_validate({"name": "qwen", "image": "x/llama:1", **rune})} if rune else {}
    return Codex(SettingsDocument.model_validate(settings or {}), dict(runes))


@pytest.mark.unit
def test_defaults_need_no_policy(paths: SystemPaths) -> None:
    """Let a fresh installation bind before the operator writes a policy.

    Args:
        paths (SystemPaths): Layout without a policy file.
    """
    assert check_policy(_codex(), paths) == []


@pytest.mark.unit
@pytest.mark.parametrize(
    ("settings", "rune", "start", "approval"),
    [
        ({"server": {"web": {"image": "evil/app:1"}}}, {}, "lychd.toml: server.web.image", 'images = ["evil/app:1"]'),
        ({"server": {"database": {"image": "db:1"}}}, {}, "lychd.toml: server.database.image", 'images = ["db"]'),
        ({"server": {"port": 7200}}, {}, "lychd.toml: server.port", "ports = [7200]"),
        ({"server": {"database": {"port": 7300}}}, {}, "lychd.toml: server.database.port", "ports = [7300]"),
        (
            {"server": {"web": {"secret_key_secret": "bank"}}},
            {},
            "lychd.toml: server.web.secret_key_secret",
            'secrets = ["bank"]',
        ),
        (
            {"server": {"database": {"password_secret": "bank"}}},
            {},
            "lychd.toml: server.database.password_secret",
            'secrets = ["bank"]',
        ),
        ({"lychd": {"library_sources": ["/srv/a"]}}, {}, "lychd.toml: lychd.library_sources", 'read_only = ["/srv/a"]'),
        ({"lychd": {"work_sources": ["/srv/a"]}}, {}, "lychd.toml: lychd.work_sources", 'read_write = ["/srv/a"]'),
        ({}, {"image": "x/llama@sha256:1"}, f"{RUNE}: image", 'images = ["x/llama"]'),
        ({}, {"port": 8100}, f"{RUNE}: port", 'images = ["x/llama"]\nports = [8100]'),
        ({}, {"devices": ["/dev/kvm"]}, f"{RUNE}: devices", 'images = ["x/llama"]\ndevices = ["/dev/kvm"]'),
        ({}, {"mounts": ["/srv/a:/a:ro,z"]}, f"{RUNE}: mounts", 'images = ["x/llama"]\nread_only = ["/srv/a"]'),
        (
            {"lychd": {"models_dir": "/srv/m"}},
            {"port": None},
            "lychd.toml: lychd.models_dir",
            'images = ["x/llama"]\nread_only = ["/srv/m"]',
        ),
    ],
)
def test_each_request_needs_its_approval(
    paths: SystemPaths, settings: dict[str, object], rune: dict[str, object], start: str, approval: str
) -> None:
    """Refuse a value without its approval, and accept it with nothing more.

    Args:
        paths (SystemPaths): Layout that receives the policy.
        settings (dict[str, object]): lychd.toml data.
        rune (dict[str, object]): Soulstone settings, or empty for none.
        start (str): Setting that the message names first.
        approval (str): Contents of policy.toml that allow the request.
    """
    codex = _codex(settings, **rune)

    assert any(problem.startswith(f"{start}: ") for problem in check_policy(codex, paths))

    paths.policy_file.write_text(approval, encoding="utf-8")
    assert check_policy(codex, paths) == []


@pytest.mark.unit
@pytest.mark.parametrize(
    ("mount", "table"),
    [
        ("/srv/a:/a", "read_write"),
        ("/srv/a:/a:ro,U", "read_write"),
        ("/srv/a/inner:/a:ro", "read_only"),
        ("/srv/a/../b:/a:ro", "read_only"),
        ("/srv:/a:ro", "read_only"),
    ],
)
def test_read_approval_covers_only_reading_that_folder(paths: SystemPaths, mount: str, table: str) -> None:
    """Refuse writing, changing the owner, and folders around or inside the approved one.

    Args:
        paths (SystemPaths): Layout that receives the policy.
        mount (str): Requested mount.
        table (str): Table that the message names.
    """
    paths.policy_file.write_text('images = ["x/llama"]\nread_only = ["/srv/a"]\n', encoding="utf-8")

    (problem,) = check_policy(_codex(mounts=[mount]), paths)

    assert f"add it to {table} in" in problem


@pytest.mark.unit
@pytest.mark.parametrize("approved", ["x/llama:2", "x/llam", "llama", "x"])
def test_similar_image_names_are_refused(paths: SystemPaths, approved: str) -> None:
    """Match the full name, and the version if the operator gave one.

    Args:
        paths (SystemPaths): Layout that receives the policy.
        approved (str): Approved image that differs from the requested one.
    """
    paths.policy_file.write_text(f'images = ["{approved}"]\n', encoding="utf-8")

    assert len(check_policy(_codex(image="x/llama:1"), paths)) == 1


@pytest.mark.unit
@pytest.mark.skipif(os.name == "nt", reason="mounts and symlinks follow POSIX rules")
@pytest.mark.parametrize("folder", ["data", "data/reactor", "etc", "etc/containers/systemd/lychd", "link"])
def test_containers_never_change_the_policy(paths: SystemPaths, tmp_path: Path, folder: str) -> None:
    """Refuse write access to the policy or the service files, even when approved.

    Args:
        paths (SystemPaths): Layout that receives the policy.
        tmp_path (Path): Parent of the layout.
        folder (str): Writable folder, relative to the parent. link points at the policy's folder.
    """
    (tmp_path / "link").symlink_to(paths.policy_file.parent)
    source = tmp_path / folder
    paths.policy_file.write_text(f'read_write = ["{source}"]\n', encoding="utf-8")

    problems = check_policy(_codex({"lychd": {"work_sources": [str(source)]}}), paths)

    assert problems
    assert all("would let a container change" in problem for problem in problems)


@pytest.mark.unit
@pytest.mark.parametrize("text", ["images = [", 'image = ["x"]', 'ports = ["many"]'])
def test_broken_policy_approves_nothing(paths: SystemPaths, text: str) -> None:
    """Report the broken file instead of falling back to the defaults.

    Args:
        paths (SystemPaths): Layout that receives the policy.
        text (str): Invalid contents of policy.toml.
    """
    paths.policy_file.write_text(text, encoding="utf-8")

    (problem,) = check_policy(_codex(), paths)

    assert problem.startswith(f"{paths.policy_file}: ")


@pytest.mark.unit
@pytest.mark.skipif(os.name == "nt", reason="Windows guesses the home directory of an unknown user")
def test_unknown_home_is_reported(paths: SystemPaths) -> None:
    """Name the approved folder whose user does not exist instead of crashing.

    Args:
        paths (SystemPaths): Layout that receives the policy.
    """
    paths.policy_file.write_text('read_only = ["/srv", "~no-such-user/models"]\n', encoding="utf-8")

    (problem,) = check_policy(_codex(), paths)

    assert problem.startswith(f"{paths.policy_file}: read_only.1: ")
    assert "~no-such-user/models" in problem
