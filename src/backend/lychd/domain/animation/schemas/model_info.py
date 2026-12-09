"""Model information advertised by a connector."""

from pydantic import BaseModel, ConfigDict, Field


class ModelInfo(BaseModel):
    """A discoverable model's identifier and optional description."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    description: str | None = None
    # ...
