"""Define mount sources and execution settings for approved workloads."""

from pathlib import Path
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

type ExecutionMode = Literal["native", "vessel", "tomb"]
type Confinement = Literal["none", "coffin"]

# These programs only produce output. Commands that open paths need runtime confinement.
COMMAND_CATALOG: Final = {
    "echo": "Print arguments.",
    "pwd": "Print the working directory.",
    "true": "Exit successfully.",
}


class MountSettings(BaseModel):
    """Local model storage and operator-selected workspace sources."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    models_dir: Path = Field(default_factory=lambda: Path.home() / "models")
    library_sources: list[Path] = Field(
        default_factory=list, description="Host directories designated for read-only access."
    )
    work_sources: list[Path] = Field(
        default_factory=list, description="Host directories designated for read-write access."
    )


class ExecutionSettings(BaseModel):
    """The selected execution environment and approved command limits."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True, frozen=True)

    mode: ExecutionMode = "native"
    sandbox: Confinement = "coffin"
    timeout_seconds: int = Field(default=60, ge=1, le=3600)
    max_output_bytes: int = Field(default=64 * 1024, ge=1024, le=16 * 1024 * 1024)
    allowed_commands: tuple[str, ...] = ()

    @field_validator("allowed_commands")
    @classmethod
    def _known_commands(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        """Require every command to be in the trusted catalog.

        Args:
            value (tuple[str, ...]): Commands granted to this job.

        Returns:
            tuple[str, ...]: Commands in approval order with duplicates removed.

        Raises:
            ValueError: A command is outside the catalog.
        """
        if unknown := set(value).difference(COMMAND_CATALOG):
            msg = f"Unknown commands in the trusted catalog: {', '.join(sorted(unknown))}."
            raise ValueError(msg)
        return tuple(dict.fromkeys(value))
