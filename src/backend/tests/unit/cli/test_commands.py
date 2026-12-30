"""Verify the standalone help, config-path, bind and unbind commands."""

from collections.abc import Mapping
from pathlib import Path

import pytest
from click.testing import CliRunner

from lychd.cli import commands
from lychd.system import paths
from lychd.system.containers import images
from lychd.system.services import systemd
from lychd.system.services.registration import Change, Registration, ServicesRunningError


@pytest.mark.unit
@pytest.mark.parametrize("args", [[], ["help"]], ids=["no-arguments", "help-command"])
def test_cli_shows_root_help(args: list[str]) -> None:
    """Match `--help` and list config-path from either help entry point.

    Args:
        args (list[str]): Arguments for bare `lychd` or the explicit `lychd help` command.
    """
    runner = CliRunner()
    result = runner.invoke(commands.cli, args)
    help_option = runner.invoke(commands.cli, ["--help"])

    assert result.exit_code == help_option.exit_code == 0
    assert result.output == help_option.output
    assert "config-path" in result.output


@pytest.mark.parametrize("command", [command.name for command in commands.COMMANDS])
def test_help_hides_developer_sections(command: str) -> None:
    """Leave the Args and Raises sections of the docstring out of every command's help.

    Args:
        command (str): Command name.
    """
    result = CliRunner().invoke(commands.cli, [command, "--help"])
    assert result.exit_code == 0
    assert "Args:" not in result.output
    assert "Raises:" not in result.output


@pytest.mark.unit
def test_config_path_prints_only_settings_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Print one line with the settings filename joined to the config directory.

    Args:
        tmp_path (Path): Temporary parent of the resolved layout directories.
        monkeypatch (pytest.MonkeyPatch): Provides an isolated runtime layout.
    """
    config = tmp_path / "config"
    monkeypatch.setattr(paths, "get_paths", lambda: paths.SystemRoots(config, tmp_path / "data", tmp_path / "cache"))

    result = CliRunner().invoke(commands.cli, ["config-path"])

    assert result.exit_code == 0
    assert result.stdout == f"{config / 'lychd.toml'}\n"
    assert result.stderr == ""


@pytest.fixture
def layout(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> paths.SystemRoots:
    """Point the CLI at empty configuration and cache directories.

    Args:
        tmp_path (Path): Temporary parent of the layout directories.
        monkeypatch (pytest.MonkeyPatch): Replaces the path lookup for the test.

    Returns:
        paths.SystemRoots: The isolated layout.
    """
    resolved = paths.SystemRoots(tmp_path / "config", tmp_path / "data", tmp_path / "cache")
    monkeypatch.setattr(paths, "get_paths", lambda: resolved)
    return resolved


class FakeRegistrar:
    """Record which definitions the CLI applies.

    Attributes:
        directory (Path): Location shown to the operator.
        applied (list[dict[str, str]]): Sets passed to apply.
        running (bool): Whether every service is active.
    """

    directory = Path("/units/lychd")

    def __init__(self) -> None:
        """Start without registered services."""
        self.applied: list[dict[str, str]] = []
        self.running = False

    def plan(self, files: Mapping[str, str]) -> list[Registration]:
        """Report every definition as new.

        Args:
            files (Mapping[str, str]): Definitions keyed by file name.

        Returns:
            list[Registration]: One entry per file.
        """
        return [
            Registration(self.directory / name, systemd.service_name(name), Change.CREATED, running=self.running)
            for name in sorted(files)
        ]

    def apply(self, files: Mapping[str, str], *, force_stop: bool) -> list[Registration]:
        """Record the set unless a running service blocks it.

        Args:
            files (Mapping[str, str]): Definitions keyed by file name.
            force_stop (bool): Accept running services.

        Returns:
            list[Registration]: The plan for the set.

        Raises:
            ServicesRunningError: Services run and force_stop is False.
        """
        if self.running and not force_stop:
            raise ServicesRunningError([systemd.service_name(name) for name in files if name.endswith(".container")])
        self.applied.append(dict(files))
        return self.plan(files)


@pytest.fixture
def registrar(monkeypatch: pytest.MonkeyPatch) -> FakeRegistrar:
    """Run the CLI as a regular Linux user with a fake service manager.

    Args:
        monkeypatch (pytest.MonkeyPatch): Replaces the platform, user and registrar.

    Returns:
        FakeRegistrar: Receives the applied definitions.
    """
    fake = FakeRegistrar()
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr("os.geteuid", lambda: 1000, raising=False)

    def create(_config_home: Path) -> FakeRegistrar:
        """Stand in for the registrar's constructor.

        Returns:
            FakeRegistrar: The shared fake.
        """
        return fake

    monkeypatch.setattr(systemd, "SystemdRegistrar", create)

    def digest(_image: str) -> str:
        """Stand in for Podman's image store.

        Returns:
            str: Digest of every image.
        """
        return "sha256:abc"

    monkeypatch.setattr(images, "local_digest", digest)
    return fake


@pytest.mark.unit
def test_bind_registers_and_shows_who_runs_each_animator(layout: paths.SystemRoots, registrar: FakeRegistrar) -> None:
    """Apply the Quadlets and name the owner of each Animator.

    Args:
        layout (paths.SystemRoots): Isolated configuration directory.
        registrar (FakeRegistrar): Receives the definitions.
    """
    runes = layout.config / "runes" / "animators"
    (runes / "soulstones").mkdir(parents=True)
    (runes / "portals").mkdir()
    (runes / "soulstones" / "a.toml").write_text('name = "boxed"\nimage = "x@sha256:1"\n')
    (runes / "portals" / "c.toml").write_text('name = "remote"\nprovider_name = "openai"\n')
    layout.policy_file.parent.mkdir(parents=True)
    layout.policy_file.write_text('images = ["x"]\n')

    result = CliRunner().invoke(commands.cli, ["bind"])

    assert result.exit_code == 0, result.output
    assert [sorted(files) for files in registrar.applied] == [
        [
            "lychd-migrate.container",
            "lychd-postgres.container",
            "lychd-provision.container",
            "lychd-soulstone-boxed.container",
            "lychd-vessel.container",
            "lychd.network",
        ]
    ]
    for job in ("migrate", "vessel"):
        assert "Image=localhost/lychd@sha256:abc\n" in registrar.applied[0][f"lychd-{job}.container"]
    assert "lychd-vessel.container → lychd-vessel.service: registered" in result.stdout
    assert "boxed: Quadlet lychd-soulstone-boxed.container" in result.stdout
    assert "remote: remote Portal, no local service" in result.stdout


@pytest.mark.unit
@pytest.mark.parametrize("command", ["bind", "unbind"])
@pytest.mark.usefixtures("layout")
def test_dry_run_applies_nothing(registrar: FakeRegistrar, command: str) -> None:
    """Show the plan only.

    Args:
        registrar (FakeRegistrar): Would receive the definitions.
        command (str): Command to preview.
    """
    result = CliRunner().invoke(commands.cli, [command, "--dry-run"])

    assert result.exit_code == 0, result.output
    assert "Dry run: nothing was changed." in result.stdout
    assert registrar.applied == []


@pytest.mark.unit
def test_bind_changes_nothing_without_approval(layout: paths.SystemRoots, registrar: FakeRegistrar) -> None:
    """Name the setting, the value and the file to edit, and register nothing.

    Args:
        layout (paths.SystemRoots): The isolated layout.
        registrar (FakeRegistrar): Records the applied sets.
    """
    layout.config.mkdir(parents=True, exist_ok=True)
    layout.config_file.write_text("[server]\nport = 7200\n", encoding="utf-8")

    result = CliRunner().invoke(commands.cli, ["bind"])

    assert result.exit_code == 1
    assert f"server.port: 7200 is not approved. To allow it, add it to ports in {layout.policy_file}." in result.stderr
    assert registrar.applied == []


@pytest.mark.unit
def test_bind_changes_nothing_for_another_database(layout: paths.SystemRoots, registrar: FakeRegistrar) -> None:
    """Report an external database beside other problems, and register nothing.

    Args:
        layout (paths.SystemRoots): The isolated layout.
        registrar (FakeRegistrar): Records the applied sets.
    """
    layout.config.mkdir(parents=True, exist_ok=True)
    layout.config_file.write_text('[server.database]\nhost = "db.example"\n', encoding="utf-8")

    result = CliRunner().invoke(commands.cli, ["bind"])

    assert result.exit_code == 1
    assert "Nothing was changed." in result.stderr
    assert "server.database.host: 'db.example' is another server" in result.stderr
    assert registrar.applied == []


@pytest.mark.unit
@pytest.mark.usefixtures("layout")
def test_bind_refuses_running_services_until_forced(registrar: FakeRegistrar) -> None:
    """Explain how to stop the services, and after a forced stop, how to start them again.

    Args:
        registrar (FakeRegistrar): Reports its services as running.
    """
    registrar.running = True

    refused = CliRunner().invoke(commands.cli, ["bind"])
    preview = CliRunner().invoke(commands.cli, ["bind", "--dry-run"])
    assert registrar.applied == []
    forced = CliRunner().invoke(commands.cli, ["bind", "--force-stop"])

    assert refused.exit_code == 1
    assert (
        "systemctl --user stop lychd-provision.service lychd-postgres.service lychd-migrate.service lychd-vessel.service"
        in refused.stderr
    )
    assert "--force-stop" in refused.stderr
    assert "The real run would refuse" in preview.stdout
    assert forced.exit_code == 0, forced.output
    assert len(registrar.applied) == 1
    assert (
        "systemctl --user start lychd-migrate.service lychd-postgres.service lychd-provision.service lychd-vessel.service"
        in forced.stdout
    )


@pytest.mark.unit
@pytest.mark.usefixtures("layout")
def test_unbind_applies_an_empty_set(registrar: FakeRegistrar) -> None:
    """Remove every registered service.

    Args:
        registrar (FakeRegistrar): Receives the empty set.
    """
    registrar.running = True

    result = CliRunner().invoke(commands.cli, ["unbind"])

    assert result.exit_code == 0, result.output
    assert registrar.applied == [{}]


@pytest.mark.unit
def test_bind_reports_every_problem_and_changes_nothing(layout: paths.SystemRoots, registrar: FakeRegistrar) -> None:
    """List a port conflict together with a value that only the Quadlet writer rejects.

    Args:
        layout (paths.SystemRoots): Isolated configuration directory.
        registrar (FakeRegistrar): Must receive nothing.
    """
    rune = layout.config / "runes" / "animators" / "soulstones" / "qwen.toml"
    rune.parent.mkdir(parents=True)
    rune.write_text('name = "qwen"\nport = 7134\nimage = "x@sha256:1"\nargs = [""]\n')

    result = CliRunner().invoke(commands.cli, ["bind"])

    assert result.exit_code == 1
    assert "Nothing was changed." in result.stderr
    assert "Host port 7134 is used by" in result.stderr
    assert "cannot be passed through a Quadlet Exec line" in result.stderr
    assert registrar.applied == []


@pytest.mark.unit
@pytest.mark.usefixtures("layout", "registrar")
def test_bind_refuses_root(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep user services under the operator's account.

    Args:
        monkeypatch (pytest.MonkeyPatch): Runs the command as root.
    """
    monkeypatch.setattr("os.geteuid", lambda: 0, raising=False)

    result = CliRunner().invoke(commands.cli, ["bind"])

    assert result.exit_code == 1
    assert "not as root" in result.stderr


@pytest.mark.unit
@pytest.mark.usefixtures("layout")
def test_bind_names_unsupported_platforms(monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail with a clear message where no service adapter exists yet.

    Args:
        monkeypatch (pytest.MonkeyPatch): Selects another platform.
    """
    monkeypatch.setattr("sys.platform", "darwin")

    result = CliRunner().invoke(commands.cli, ["bind"])

    assert result.exit_code == 1
    assert "supports only Linux" in result.stderr
