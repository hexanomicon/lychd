"""Describe Nexus Execution settings and locally detected command availability."""

from dataclasses import dataclass
from typing import Literal

from lychd.config.components.sandbox import Confinement, ExecutionMode


@dataclass(frozen=True, slots=True)
class CommandView:
    """Catalog command with its configured approval and local availability."""

    name: str
    description: str
    allowed: bool
    available: bool


@dataclass(frozen=True, slots=True)
class ExecutionView:
    """Execution settings and the launcher status available without starting a job."""

    mode: ExecutionMode
    sandbox: Confinement
    launcher: Literal["unavailable", "unverified"]
    timeout_seconds: int
    max_output_bytes: int
    commands: tuple[CommandView, ...]
