"""Verify CLI logging on a terminal and through a pipe."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from lychd.cli import commands


@pytest.mark.integration
@pytest.mark.parametrize("terminal", [True, False], ids=["terminal-diagnostics", "piped-diagnostics"])
def test_cli_diagnostics_follow_stderr(*, terminal: bool) -> None:
    """Keep command output on stdout and render a structured event for stderr's destination.

    Args:
        terminal (bool): Whether stderr reports a terminal. Stdout reports the opposite.
    """
    program = """
import sys
import click
import structlog
from lychd.__main__ import main
from lychd.cli.commands import cli

terminal = sys.argv[1] == "tty"
sys.stderr.isatty = lambda: terminal
sys.stdout.isatty = lambda: not terminal

@cli.command()
def probe():
    click.echo("command result")
    structlog.get_logger().info("ready", component="cli")

sys.argv[1:] = ["probe"]
main()
"""
    result = subprocess.run(  # noqa: S603 - fixed probe and arguments, isolated structlog state.
        [sys.executable, "-c", program, "tty" if terminal else "pipe"],
        cwd=Path(commands.__file__).resolve().parents[2],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == "command result\n"
    if terminal:
        assert "ready" in result.stderr
        assert "component" in result.stderr
        assert not result.stderr.startswith("{")
    else:
        event = json.loads(result.stderr)
        assert event["message"] == "ready"
        assert event["component"] == "cli"
