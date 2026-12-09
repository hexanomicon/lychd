"""Verify which command lines pass the catalog and folder checks."""

import pytest

from lychd.config.settings import ExecutionSettings
from lychd.domain.sandbox.arguments import check_command
from lychd.domain.sandbox.errors import AccessDeniedError, CommandDeniedError
from tests.conftest import SandboxLayout


def _check(layout: SandboxLayout, *argv: str, execution: ExecutionSettings | None = None) -> None:
    """Check a command line from the Crypt folder.

    Args:
        layout: The temporary folders and their policy.
        *argv: The command and its arguments.
        execution: Settings to use instead of the layout's.
    """
    check_command(layout.policy, execution or layout.settings.execution, argv, layout.crypt)


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [
        ("ls",),
        ("ls", "-la", "{library}"),
        ("cat", "{library}/notes.txt"),
        ("grep", "-n", "alpha", "{library}/notes.txt"),
        ("grep", "/api/", "{library}/notes.txt"),  # the pattern is not a path
        ("sort", "-r", "{library}/notes.txt"),
        ("head", "-n", "5", "{library}/notes.txt"),
        ("cp", "{library}/notes.txt", "copy.txt"),
        ("mkdir", "-p", "a/b"),
        ("touch", "{work}/new.txt"),
        ("mv", "a", "b"),
        ("uniq", "{library}/notes.txt", "unique.txt"),
        ("echo", "/etc/passwd"),  # echo takes no paths
        ("test", "-f", "{library}/notes.txt"),
    ],
)
def test_allowed_command_lines(sandbox_layout: SandboxLayout, argv: tuple[str, ...]) -> None:
    """Accept switched-on commands whose paths stay in the right folders."""
    folders = {"library": sandbox_layout.library, "work": sandbox_layout.work}
    _check(sandbox_layout, *(arg.format(**folders) for arg in argv))


@pytest.mark.unit
@pytest.mark.parametrize("name", ["rm", "python", "python3", "bash", "sh", "git", "find", "sed", "awk", "curl"])
def test_commands_outside_the_catalog_are_refused(sandbox_layout: SandboxLayout, name: str) -> None:
    """Refuse every command that is not in the catalog."""
    with pytest.raises(CommandDeniedError, match="not in the LychD command catalog"):
        _check(sandbox_layout, name, "x")


@pytest.mark.unit
def test_switched_off_command_is_refused(sandbox_layout: SandboxLayout) -> None:
    """Refuse a catalog command that lychd.toml switches off."""
    execution = ExecutionSettings(allowed_commands=["ls"])
    with pytest.raises(CommandDeniedError, match="switched off"):
        _check(sandbox_layout, "cat", "file", execution=execution)


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [
        ("sort", "-o", "out", "file"),
        ("sort", "-ro", "out", "file"),
        ("sort", "--output=out", "file"),
        ("sort", "--compress-program=sh", "file"),
        ("cp", "-t", "dest", "file"),
        ("cp", "-L", "src", "dest"),
        ("mv", "--target-directory=dest", "file"),
        ("grep", "-f", "patterns", "file"),
        ("grep", "-R", "pattern"),
        ("tail", "-f", "file"),
        ("wc", "--files0-from=list"),
    ],
)
def test_refused_options(sandbox_layout: SandboxLayout, argv: tuple[str, ...]) -> None:
    """Refuse options that write elsewhere, read unchecked files, follow symlinks or run programs."""
    with pytest.raises(CommandDeniedError, match="option is not allowed"):
        _check(sandbox_layout, *argv)


@pytest.mark.unit
@pytest.mark.parametrize(
    "argv",
    [
        ("cat", "/etc/passwd"),
        ("cat", "{outside}/secret.txt"),
        ("cat", "--", "{outside}/secret.txt"),
        ("grep", "-e", "x", "{outside}/secret.txt"),  # with -e the first operand is a file
        ("grep", "--regexp", "x", "{outside}/secret.txt"),
        ("ls", "--hide={outside}"),  # option values are checked too
        ("cp", "{outside}/secret.txt", "copy.txt"),
        ("cp", "{library}/notes.txt", "{outside}/copy.txt"),
        ("cp", "notes.txt", "{library}/copy.txt"),  # destination is read-only
        ("mv", "{library}/notes.txt", "moved.txt"),  # moving removes the read-only source
        ("touch", "{library}/new.txt"),
        ("mkdir", "../escape"),
        ("uniq", "{library}/notes.txt", "{library}/out.txt"),
        ("test", "-e", "{outside}/secret.txt"),
    ],
)
def test_paths_are_checked(sandbox_layout: SandboxLayout, argv: tuple[str, ...]) -> None:
    """Refuse reads outside the shared folders and writes outside the read-write ones."""
    folders = {"library": sandbox_layout.library, "outside": sandbox_layout.outside}
    with pytest.raises(AccessDeniedError):
        _check(sandbox_layout, *(arg.format(**folders) for arg in argv))


@pytest.mark.unit
def test_empty_command_is_refused(sandbox_layout: SandboxLayout) -> None:
    """Refuse an empty command line."""
    with pytest.raises(CommandDeniedError, match="no command"):
        _check(sandbox_layout)
