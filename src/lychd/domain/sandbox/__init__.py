"""Limit what the agent can read, write and run.

Start with `service.Sandbox`: built from settings with `Sandbox.from_settings`, it offers the three
guarded operations `read_file`, `write_file` and `run`. Underneath:

- `policy` builds the folder rules (`build_policy`) and `guard` checks a path against them.
- `arguments` checks a command line against the catalog in `lychd.config.commands`.
- `executor` spawns checked commands; `get_executor` picks the backend named in settings.
- `files` reads and writes files; `schemas` holds the data shapes; `errors` the refusals.
- `grants` lets the operator share or unshare a path, saved in `lychd.toml`.
"""

from lychd.domain.sandbox.errors import (
    AccessDeniedError,
    CommandDeniedError,
    GrantOverriddenError,
    GrantRefusedError,
    OptionDeniedError,
    SandboxDeniedError,
)
from lychd.domain.sandbox.executor import DirectExecutor, Executor, get_executor
from lychd.domain.sandbox.grants import grant, revoke
from lychd.domain.sandbox.policy import build_policy
from lychd.domain.sandbox.schemas import AccessPolicy, AccessRoot, CommandResult, FileText, Limits, ProcessOutput
from lychd.domain.sandbox.service import SYSTEM_PATH, Sandbox

__all__ = [
    "SYSTEM_PATH",
    "AccessDeniedError",
    "AccessPolicy",
    "AccessRoot",
    "CommandDeniedError",
    "CommandResult",
    "DirectExecutor",
    "Executor",
    "FileText",
    "GrantOverriddenError",
    "GrantRefusedError",
    "Limits",
    "OptionDeniedError",
    "ProcessOutput",
    "Sandbox",
    "SandboxDeniedError",
    "build_policy",
    "get_executor",
    "grant",
    "revoke",
]
