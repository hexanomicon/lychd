"""Define the shared validation policy for TOML rune schemas."""

from abc import ABC

from pydantic import BaseModel, ConfigDict


class RuneConfig(BaseModel, ABC):
    """Base schema for one TOML rune."""

    model_config = ConfigDict(extra="forbid")
