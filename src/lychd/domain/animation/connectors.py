"""Endpoint and capability interfaces implemented by animator connectors."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from pydantic_ai.models import Model
    from pydantic_ai.toolsets import AbstractToolset

    from lychd.domain.animation.schemas.model_info import ModelInfo


class Connector(ABC):
    @property
    @abstractmethod
    def kind(self) -> str:
        """Return the connector's protocol family."""

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Return the endpoint root used by this connector."""


class ModelConnector(ABC):
    @abstractmethod
    def list_models(self) -> Sequence[ModelInfo]:
        """Return the models available through this connector."""

    @abstractmethod
    def get_model(self, *, model_id: str | None = None) -> Model:
        """Return the requested model, or the connector's default model."""


class ToolConnector(ABC):
    @abstractmethod
    def get_toolsets(self) -> Sequence[AbstractToolset]:
        """Return the toolsets exposed by this connector."""
