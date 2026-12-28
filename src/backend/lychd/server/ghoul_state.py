"""Record the Ghoul's state in a small file so that Vessel's HTTP process can report it."""

from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import asdict, dataclass
from enum import StrEnum
from pathlib import Path
from typing import Final

STATE_FILENAME: Final = "ghoul.json"
# The supervisor refreshes the file about every five seconds, so a file this old means it stopped.
DEFAULT_MAX_AGE: Final = 30.0


class GhoulPhase(StrEnum):
    """Where the Ghoul is in its life under the supervisor."""

    STARTING = "starting"
    RUNNING = "running"
    RESTARTING = "restarting"
    STOPPING = "stopping"
    FAILED = "failed"


@dataclass(frozen=True, slots=True)
class GhoulState:
    """The Ghoul's state at one moment.

    Attributes:
        phase (GhoulPhase): What the supervisor last saw.
        updated_at (float): Unix time of the last write. The supervisor rewrites it as a heartbeat.
        restarts (int): How many times the supervisor restarted the Ghoul since Vessel started.
    """

    phase: GhoulPhase
    updated_at: float
    restarts: int = 0


def default_state_dir() -> Path:
    """Return the folder for the state file, which the non-root container user can write.

    Returns:
        Path: A `lychd` folder inside the system's temporary directory.
    """
    return Path(tempfile.gettempdir()) / "lychd"


def write_state(state: GhoulState, directory: Path | None = None) -> None:
    """Replace the state file in one step, so that a reader never sees half of it.

    Args:
        state (GhoulState): State to record.
        directory (Path | None): Folder for the file. Omission uses the default folder.

    Raises:
        OSError: The folder or file cannot be written.
    """
    target_dir = directory or default_state_dir()
    target_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    payload = json.dumps({**asdict(state), "phase": state.phase.value})
    descriptor, temporary = tempfile.mkstemp(dir=target_dir, prefix=".ghoul-", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(payload)
        Path(temporary).replace(target_dir / STATE_FILENAME)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def read_state(directory: Path | None = None) -> GhoulState | None:
    """Read the state file.

    Args:
        directory (Path | None): Folder that holds the file. Omission uses the default folder.

    Returns:
        GhoulState | None: The recorded state, or None when the file is missing, unreadable or not valid.
    """
    path = (directory or default_state_dir()) / STATE_FILENAME
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return GhoulState(
            phase=GhoulPhase(raw["phase"]), updated_at=float(raw["updated_at"]), restarts=int(raw["restarts"])
        )
    except (OSError, ValueError, KeyError, TypeError):
        return None


def is_operational(state: GhoulState | None, *, now: float | None = None, max_age: float = DEFAULT_MAX_AGE) -> bool:
    """Decide whether the Ghoul counts as operational.

    Args:
        state (GhoulState | None): Result of `read_state`.
        now (float | None): Unix time to compare with. Omission uses the current time.
        max_age (float): Seconds after which an unrefreshed state no longer counts.

    Returns:
        bool: True when the Ghoul is running and the supervisor refreshed the file recently.
    """
    if state is None or state.phase is not GhoulPhase.RUNNING:
        return False
    return (time.time() if now is None else now) - state.updated_at <= max_age
