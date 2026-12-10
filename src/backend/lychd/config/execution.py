"""Define ExecutionSettings for approved workload placement, confinement, and limits."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from lychd.config.commands import COMMAND_CATALOG

type ExecutionMode = Literal["native", "vessel", "tomb"]
type Confinement = Literal["none", "coffin"]


class ExecutionSettings(BaseModel):
    """The selected execution environment and approved command limits."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True, frozen=True)

    mode: ExecutionMode = Field(
        default="native", description="Where approved commands run: natively, inside Vessel, or in a Tomb."
    )
    sandbox: Confinement = Field(default="coffin", description="Confinement applied to each command.")
    timeout_seconds: int = Field(default=60, ge=1, le=3600, description="Seconds before a running command is stopped.")
    max_output_bytes: int = Field(
        default=64 * 1024, ge=1024, le=16 * 1024 * 1024, description="Maximum output kept from one command."
    )
    allowed_commands: tuple[str, ...] = Field(
        default=(), description="Commands from the trusted catalog that jobs may run."
    )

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
