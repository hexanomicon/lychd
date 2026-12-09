"""Define the curated catalog of commands the agent may run.

The operator can switch catalog entries off in `lychd.toml` but cannot add new ones. Every entry
here must be safe under app-level checks alone: it must not run other programs, and every file it
touches must appear in its arguments, where the sandbox can check it. Interpreters, `git`,
`find`, `sed` and `awk` stay out until an OS sandbox enforces the same folder rules.
"""

from dataclasses import dataclass
from typing import Final, Literal

type OperandAccess = Literal["read", "write", "none"]


@dataclass(frozen=True, slots=True)
class CommandSpec:
    """How one command uses its arguments.

    Attributes:
        name: Executable name, looked up on a fixed system PATH.
        description: One line for the Execution page.
        operands: Access every path operand needs. `none` means operands are not paths.
        last_operand_write: With two or more operands, the last one is written (`cp`, `uniq`).
        pattern_first: The first operand is a search pattern, not a path (`grep`).
        denied_short: Single-letter options that are refused, even inside a cluster like `-ro`.
        denied_long: Long options that are refused, with or without `=value`.
    """

    name: str
    description: str
    operands: OperandAccess
    last_operand_write: bool = False
    pattern_first: bool = False
    denied_short: frozenset[str] = frozenset()
    denied_long: frozenset[str] = frozenset()


_CATALOG: Final[tuple[CommandSpec, ...]] = (
    CommandSpec("ls", "List folder contents", "read"),
    CommandSpec("cat", "Print file contents", "read"),
    CommandSpec("head", "Print the first lines of a file", "read"),
    # -f/-F follow a file forever; the run timeout would end it, but it is never useful here.
    CommandSpec(
        "tail",
        "Print the last lines of a file",
        "read",
        denied_short=frozenset({"f", "F"}),
        denied_long=frozenset({"--follow"}),
    ),
    CommandSpec("wc", "Count lines, words and bytes", "read", denied_long=frozenset({"--files0-from"})),
    CommandSpec(
        "grep",
        "Search files for a pattern",
        "read",
        pattern_first=True,
        # -f reads patterns from an unchecked file; -R follows symlinks out of the allowed folders.
        denied_short=frozenset({"f", "R"}),
        denied_long=frozenset({"--file", "--dereference-recursive"}),
    ),
    CommandSpec(
        "sort",
        "Sort lines of text",
        "read",
        # -o writes a file; -T picks a temp folder; --compress-program runs another program.
        denied_short=frozenset({"o", "T"}),
        denied_long=frozenset({"--output", "--temporary-directory", "--compress-program", "--files0-from"}),
    ),
    CommandSpec("uniq", "Remove repeated lines", "read", last_operand_write=True),
    CommandSpec("diff", "Compare files line by line", "read"),
    CommandSpec("mkdir", "Create folders", "write"),
    CommandSpec("touch", "Create empty files or update timestamps", "write"),
    CommandSpec(
        "cp",
        "Copy files and folders",
        "read",
        last_operand_write=True,
        # -t moves the destination into an option; -L/-H copy what symlinks point to.
        denied_short=frozenset({"t", "L", "H"}),
        denied_long=frozenset({"--target-directory", "--dereference"}),
    ),
    CommandSpec(
        "mv",
        "Move or rename files",
        "write",
        denied_short=frozenset({"t"}),
        denied_long=frozenset({"--target-directory"}),
    ),
    CommandSpec("echo", "Print text", "none"),
    CommandSpec("pwd", "Print the current folder", "none"),
    CommandSpec("test", "Check a file or compare values", "read"),
    CommandSpec("true", "Do nothing, successfully", "none"),
)

COMMAND_CATALOG: Final[dict[str, CommandSpec]] = {spec.name: spec for spec in _CATALOG}
