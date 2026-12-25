"""Verify loading lychd.toml and the runes as one validated configuration."""

import os
from pathlib import Path

import pytest

from lychd.config.codex import CodexError, load_codex, read_codex
from lychd.config.runes.animation import PortalConfig, SoulstoneConfig

SOULSTONES = Path("runes/animators/soulstones")
PORTALS = Path("runes/animators/portals")


def _write(root: Path, relative: Path | str, text: str) -> None:
    """Write one file under the Codex, creating its directories.

    Args:
        root (Path): Codex directory.
        relative (Path | str): Path under the Codex.
        text (str): File contents.
    """
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.mark.unit
def test_empty_codex_uses_defaults(tmp_path: Path) -> None:
    """Load default settings and no runes when nothing has been written.

    Args:
        tmp_path (Path): Empty Codex directory.
    """
    codex = load_codex(tmp_path)

    assert codex.settings.server.port == 7134
    assert codex.runes == {}


@pytest.mark.unit
def test_runes_load_by_directory(tmp_path: Path) -> None:
    """Validate each file with the schema of its directory and key it by its Codex path.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, "lychd.toml", "[server]\nport = 7200\n")
    _write(tmp_path, SOULSTONES / "qwen.toml", 'name = "qwen"\nport = 8100\nimage = "x"\n')
    _write(tmp_path, PORTALS / "openai.toml", 'name = "openai"\nprovider_name = "openai"\n')

    codex = load_codex(tmp_path)

    assert codex.settings.server.port == 7200
    assert list(codex.runes) == ["runes/animators/portals/openai.toml", "runes/animators/soulstones/qwen.toml"]
    assert [rune.name for rune in codex.runes_of(SoulstoneConfig)] == ["qwen"]
    assert [rune.name for rune in codex.runes_of(PortalConfig)] == ["openai"]


@pytest.mark.unit
def test_every_problem_is_reported_together(tmp_path: Path) -> None:
    """Report invalid TOML, failed validation and misplaced files in one error.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, "lychd.toml", "[server\n")
    _write(tmp_path, SOULSTONES / "bad-name.toml", 'name = "Not Valid"\nimage = "x"\n')
    _write(tmp_path, SOULSTONES / "extra.toml", 'name = "extra"\nunknown = 1\nimage = "x"\n')
    _write(tmp_path, "runes/stray.toml", 'name = "stray"\n')

    with pytest.raises(CodexError) as caught:
        load_codex(tmp_path)

    problems = caught.value.problems
    assert len(problems) == 4
    assert problems[0].startswith("lychd.toml: invalid TOML")
    assert any(problem.startswith("runes/animators/soulstones/bad-name.toml: name:") for problem in problems)
    assert any(problem.startswith("runes/animators/soulstones/extra.toml: unknown:") for problem in problems)
    assert any(problem.startswith("runes/stray.toml: not in a rune directory") for problem in problems)


@pytest.mark.unit
def test_reservations_are_checked_across_files(tmp_path: Path) -> None:
    """Reject a rune port taken by lychd.toml and an animator name used twice.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, SOULSTONES / "a.toml", 'name = "same"\nport = 7134\nimage = "x"\n')
    _write(tmp_path, PORTALS / "b.toml", 'name = "same"\nprovider_name = "openai"\n')

    with pytest.raises(CodexError) as caught:
        load_codex(tmp_path)

    message = str(caught.value)
    assert "Host port 7134 is used by lychd.toml: server.port, runes/animators/soulstones/a.toml: port" in message
    assert (
        "animator-name reservation at runes/animators/portals/b.toml.name, runes/animators/soulstones/a.toml.name"
        in message
    )


@pytest.mark.unit
def test_environment_overrides_are_ignored(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Describe the files, not the current process's environment.

    Args:
        tmp_path (Path): Codex directory.
        monkeypatch (pytest.MonkeyPatch): Sets an override that must not apply.
    """
    monkeypatch.setenv("SERVER__PORT", "9999")

    assert load_codex(tmp_path).settings.server.port == 7134


@pytest.mark.unit
def test_collisions_are_reported_beside_invalid_files(tmp_path: Path) -> None:
    """Check the valid files against each other even when lychd.toml and another rune are invalid.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, "lychd.toml", "[server]\nport = 0\n")
    _write(tmp_path, SOULSTONES / "a.toml", 'name = "a"\nport = 7134\nimage = "x"\n')
    _write(tmp_path, SOULSTONES / "b.toml", 'name = "b"\nport = 7134\nimage = "x"\n')
    _write(tmp_path, SOULSTONES / "c.toml", 'name = "Not Valid"\nimage = "x"\n')

    _, problems = read_codex(tmp_path)

    assert len(problems) == 3
    # The invalid lychd.toml contributes no default port.
    ports = "runes/animators/soulstones/a.toml: port, runes/animators/soulstones/b.toml: port"
    assert f"Host port 7134 is used by {ports}" in problems


@pytest.mark.unit
@pytest.mark.parametrize(
    ("settings", "conflict"),
    [
        ("[server.database]\nport = 8100\n", True),
        ("[vite]\nport = 8100\ndev_mode = true\n", True),
        ("[vite]\nport = 8100\n", False),
    ],
    ids=["database", "vite-development", "vite-off"],
)
def test_only_host_listeners_reserve_ports(tmp_path: Path, settings: str, conflict: bool) -> None:  # noqa: FBT001
    """Compare a Soulstone's port with the ports this host really opens.

    Args:
        tmp_path (Path): Codex directory.
        settings (str): lychd.toml contents that mention port 8100.
        conflict (bool): Whether that port is a listener on this host.
    """
    _write(tmp_path, "lychd.toml", settings)
    _write(tmp_path, SOULSTONES / "a.toml", 'name = "a"\nport = 8100\ncontainer_port = 7134\nimage = "x"\n')

    _, problems = read_codex(tmp_path)

    assert bool(problems) is conflict


@pytest.mark.unit
def test_child_rune_overrides_its_parent(tmp_path: Path) -> None:
    """Inherit every setting but the name, at any depth, and use the schema of the rune directory.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(
        tmp_path,
        SOULSTONES / "qwen.toml",
        'name = "qwen"\nruntime = "llama.cpp"\nport = 8100\nargs = ["a"]\nimage = "x"\n',
    )
    _write(tmp_path, SOULSTONES / "qwen/long.toml", 'name = "qwen-long"\nport = 8101\nargs = ["b"]\n')
    _write(tmp_path, SOULSTONES / "qwen/long/gpu.toml", 'name = "qwen-gpu"\nport = 8102\n')

    codex = load_codex(tmp_path)

    runes = [(rune.name, rune.runtime, rune.port, rune.args) for rune in codex.runes_of(SoulstoneConfig)]
    assert sorted(runes) == [
        ("qwen", "llama.cpp", 8100, ["a"]),
        ("qwen-gpu", "llama.cpp", 8102, ["b"]),
        ("qwen-long", "llama.cpp", 8101, ["b"]),
    ]


@pytest.mark.unit
def test_child_rune_problems_name_the_child(tmp_path: Path) -> None:
    """Report a missing parent, an unreadable parent, a missing name and an inherited port.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, SOULSTONES / "orphan/a.toml", 'name = "a"\n')
    _write(tmp_path, SOULSTONES / "broken.toml", "name = \n")
    _write(tmp_path, SOULSTONES / "broken/b.toml", 'name = "b"\n')
    _write(tmp_path, SOULSTONES / "qwen.toml", 'name = "qwen"\nport = 8100\nimage = "x"\n')
    _write(tmp_path, SOULSTONES / "qwen/c.toml", "port = 8101\n")
    _write(tmp_path, SOULSTONES / "qwen/d.toml", 'name = "d"\n')

    _, problems = read_codex(tmp_path)

    text = "\n".join(problems)
    assert len(problems) == 5
    assert "orphan/a.toml: its parent rune runes/animators/soulstones/orphan.toml does not exist" in text
    assert "broken/b.toml: not checked, because its parent rune cannot be read" in text
    assert "qwen/c.toml: name: Field required" in text
    assert "Host port 8100 is used by" in text


@pytest.mark.unit
def test_every_soulstone_needs_an_image(tmp_path: Path) -> None:
    """Require an image after inheritance, so a child may take its parent's.

    Args:
        tmp_path (Path): Codex directory.
    """
    _write(tmp_path, SOULSTONES / "bare.toml", 'name = "bare"\n')
    _write(tmp_path, SOULSTONES / "bare/own.toml", 'name = "own"\nimage = "x"\n')
    _write(tmp_path, SOULSTONES / "boxed.toml", 'name = "boxed"\nimage = "x"\n')
    _write(tmp_path, SOULSTONES / "boxed/child.toml", 'name = "child"\n')

    codex, problems = read_codex(tmp_path)

    assert problems == ["runes/animators/soulstones/bare.toml: image: Field required"]
    assert [(rune.name, rune.image) for rune in codex.runes_of(SoulstoneConfig)] == [
        ("own", "x"),
        ("boxed", "x"),
        ("child", "x"),
    ]


@pytest.mark.unit
def test_every_owner_of_each_contested_port_is_named(tmp_path: Path) -> None:
    """Include the default server port and every rune sharing either listener.

    Args:
        tmp_path (Path): Codex directory.
    """
    for name, port in {"alpha": 7134, "beta": 8123, "gamma": 7134, "delta": 8123, "unused": 8124}.items():
        _write(tmp_path, SOULSTONES / f"{name}.toml", f'name = "{name}"\nport = {port}\nimage = "x"\n')

    _, problems = read_codex(tmp_path)

    prefix = "runes/animators/soulstones/"
    assert problems == [
        f"Host port 7134 is used by lychd.toml: server.port, {prefix}alpha.toml: port, {prefix}gamma.toml: port",
        f"Host port 8123 is used by {prefix}beta.toml: port, {prefix}delta.toml: port",
    ]


@pytest.mark.unit
def test_paths_that_hide_settings_are_problems(tmp_path: Path) -> None:
    """Report a broken link and a linked rune folder instead of loading as if they were absent.

    Args:
        tmp_path (Path): Codex directory.
    """
    (tmp_path / "lychd.toml").symlink_to(tmp_path / "missing.toml")
    _write(tmp_path, "elsewhere/qwen.toml", 'name = "qwen"\n')
    (tmp_path / SOULSTONES).mkdir(parents=True)
    (tmp_path / SOULSTONES / "linked").symlink_to(tmp_path / "elsewhere")

    _, problems = read_codex(tmp_path)

    assert problems == [
        "lychd.toml: cannot be read: No such file or directory",
        "runes/animators/soulstones/linked: is a symbolic link to a directory. Link the rune files instead.",
    ]


@pytest.mark.unit
@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason="needs enforced POSIX permissions")
@pytest.mark.parametrize("locked", [".", "runes", "runes/animators/soulstones"])
def test_unreadable_directories_are_problems(tmp_path: Path, locked: str) -> None:
    """Report a directory without permissions, so bind never drops the services it declares.

    Args:
        tmp_path (Path): Parent of the Codex directory.
        locked (str): Directory under the Codex that the user cannot open.
    """
    codex_dir = tmp_path / "codex"
    _write(codex_dir, SOULSTONES / "qwen.toml", 'name = "qwen"\nimage = "x"\n')
    (codex_dir / locked).chmod(0)
    try:
        _, problems = read_codex(codex_dir)
    finally:
        (codex_dir / locked).chmod(0o700)

    assert any(problem.endswith("Permission denied") for problem in problems)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("setting", "value"),
    [
        ("models_dir", "models"),
        ("library_sources", "books"),
        ("library_sources", "~/books"),
        ("work_sources", "work"),
        ("work_sources", "~/work"),
    ],
)
def test_relative_host_directories_are_rejected(tmp_path: Path, setting: str, value: str) -> None:
    """Refuse a path that Podman would silently turn into an empty named volume.

    Args:
        tmp_path (Path): Codex directory.
        setting (str): Setting that a container mounts.
        value (str): Relative path.
    """
    literal = f'"{value}"' if setting == "models_dir" else f'["{value}"]'
    _write(tmp_path, "lychd.toml", f"[lychd]\n{setting} = {literal}\n")

    _, problems = read_codex(tmp_path)

    assert len(problems) == 1
    assert setting in problems[0]
    assert "must be an absolute path" in problems[0]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("[lych]", "lych"),
        ("[server]\ncontainer = false", "server.container"),
        ("[server.database]\nmanaged = false", "server.database.managed"),
        ("[server.web]\npicture = 'x'", "server.web.picture"),
        ("[server.logging]\nverbosity = 'INFO'", "server.logging.verbosity"),
        ("[server.jobs]\nmax = 2", "server.jobs.max"),
    ],
)
def test_unknown_settings_are_problems(tmp_path: Path, text: str, key: str) -> None:
    """Report an unknown key in any table instead of registering services from defaults.

    Args:
        tmp_path (Path): Codex directory.
        text (str): Contents of lychd.toml.
        key (str): Setting that the problem names.
    """
    (tmp_path / "lychd.toml").write_text(text)

    _, problems = read_codex(tmp_path)

    assert len(problems) == 1
    assert key in problems[0]
