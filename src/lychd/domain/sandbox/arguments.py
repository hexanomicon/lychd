"""Check a command line against the catalog and the folder rules: `check_command`.

Commands run without a shell, so there are no pipes, redirections, globs or variables: each
argument reaches the program exactly as given. Every argument that could be a path is checked,
including the values of `--option=value`. Checking a non-path such as `-n 5` as a path is harmless:
it resolves inside the working folder, which has already been checked. The catalog itself lives in
`lychd.config.commands`, because the settings validator needs it too.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from lychd.config.commands import COMMAND_CATALOG, CommandSpec
from lychd.config.settings import ExecutionSettings
from lychd.domain.sandbox.errors import CommandDeniedError, OptionDeniedError
from lychd.domain.sandbox.guard import check_access
from lychd.domain.sandbox.schemas import Access, AccessPolicy


@dataclass(frozen=True, slots=True)
class _ParsedArgs:
    """Arguments split into operands and option values.

    Attributes:
        operands: Arguments that are not options, in order.
        option_values: Values given as `--option=value`.
        has_explicit_pattern: True if `-e` or `--regexp` supplied the search pattern.
    """

    operands: list[str]
    option_values: list[str]
    has_explicit_pattern: bool


def _parse(spec: CommandSpec, args: Sequence[str]) -> _ParsedArgs:
    """Split arguments and refuse options the catalog entry denies.

    Args:
        spec: The catalog entry for the command.
        args: The arguments after the command name.

    Returns:
        Operands, option values, and whether the pattern came from an option.

    Raises:
        OptionDeniedError: An argument uses a refused short or long option.
    """
    operands: list[str] = []
    option_values: list[str] = []
    has_explicit_pattern = False
    end_of_options = False
    for arg in args:
        if end_of_options or arg == "-" or not arg.startswith("-"):
            operands.append(arg)
        elif arg == "--":
            end_of_options = True
        elif arg.startswith("--"):
            flag, _, value = arg.partition("=")
            if flag in spec.denied_long:
                raise OptionDeniedError(spec.name, flag)
            has_explicit_pattern |= flag == "--regexp"
            if value:
                option_values.append(value)
        else:
            letters = arg[1:]
            if denied := sorted(set(letters) & spec.denied_short):
                raise OptionDeniedError(spec.name, f"-{denied[0]}")
            has_explicit_pattern |= "e" in letters
    return _ParsedArgs(operands, option_values, has_explicit_pattern)


def check_command(policy: AccessPolicy, execution: ExecutionSettings, argv: Sequence[str], cwd: Path) -> CommandSpec:
    """Allow a command only if it is switched on and every path it names passes the folder rules.

    Args:
        policy: The folders the agent may use.
        execution: Execution settings with the switched-on commands.
        argv: The command and its arguments, as the agent gave them.
        cwd: The resolved working folder the command will run in.

    Returns:
        The catalog entry for the command.

    Raises:
        CommandDeniedError: The command is unknown, switched off, or uses a refused option.
        AccessDeniedError: A path argument is outside the allowed folders or read-only.
    """
    if not argv:
        raise CommandDeniedError(command="", reason="no command given")
    name = argv[0]
    spec = COMMAND_CATALOG.get(name)
    if spec is None:
        raise CommandDeniedError(name, "not in the LychD command catalog")
    if name not in execution.allowed_commands:
        raise CommandDeniedError(name, "switched off in lychd.toml")
    if spec.operands == "none":
        return spec

    parsed = _parse(spec, argv[1:])
    paths = [operand for operand in parsed.operands if operand != "-"]
    if spec.pattern_first and not parsed.has_explicit_pattern and paths:
        paths = paths[1:]

    access: Access = "write" if spec.operands == "write" else "read"
    checks: list[tuple[str, Access]] = [(path, access) for path in paths]
    if spec.last_operand_write and len(checks) >= 2:  # noqa: PLR2004 - source(s) then destination
        checks[-1] = (checks[-1][0], "write")
    checks.extend((value, access) for value in parsed.option_values)

    for raw, needed in checks:
        check_access(policy, raw, needed, cwd, expand_user=False)
    return spec
