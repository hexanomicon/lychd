"""Verify early denial at the boundary between approved jobs and the launcher."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from lychd.config.components.sandbox import ExecutionSettings
from lychd.domain.sandbox import service
from lychd.domain.sandbox.execution.arguments import CommandDeniedError
from lychd.domain.sandbox.paths.policy import AccessPolicy, AccessRoot
from lychd.system.processes import native_process_supported

if TYPE_CHECKING:
    from pathlib import Path
    from unittest.mock import Mock


@pytest.mark.parametrize(
    ("settings", "argv"),
    [
        (ExecutionSettings(sandbox="none"), ("echo", "text")),
        (ExecutionSettings(allowed_commands=("echo",)), ("echo", "text")),
        (ExecutionSettings(mode="vessel", sandbox="none", allowed_commands=("echo",)), ("echo", "text")),
        (ExecutionSettings(sandbox="none", allowed_commands=("pwd",)), ("pwd", "extra")),
    ],
)
@pytest.mark.unit
def test_restricted_command_never_launches(tmp_path: Path, settings: ExecutionSettings, argv: tuple[str, ...]) -> None:
    """Refuse unapproved arguments, commands, and launch environments before any process starts.

    Args:
        tmp_path (Path): Working path supplied to the request.
        settings (ExecutionSettings): Approved runtime selection and command catalog subset.
        argv (tuple[str, ...]): Command line that fails approval.
    """
    from unittest.mock import patch

    launcher: Mock
    with patch.object(service, "run_process") as launcher, pytest.raises(CommandDeniedError):
        service.run_command(AccessPolicy(), settings, argv, cwd=tmp_path)
    launcher.assert_not_called()


@pytest.mark.integration
@pytest.mark.skipif(not native_process_supported(), reason="requires the Linux native process launcher")
def test_approved_native_command_receives_literal_arguments(tmp_path: Path) -> None:
    """Run an approved command through the actual launcher with its arguments intact.

    Args:
        tmp_path (Path): Approved working directory for the process.
    """
    profile = AccessPolicy(roots=(AccessRoot(tmp_path, "ro"),))
    execution = ExecutionSettings(sandbox="none", allowed_commands=("echo",))
    output = service.run_command(profile, execution, ("echo", "literal * ; text"), cwd=tmp_path)
    assert output.exit_code == 0
    assert output.stdout == "literal * ; text\n"
