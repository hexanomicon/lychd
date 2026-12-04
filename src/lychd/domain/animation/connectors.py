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
        """Identify the connector protocol.

        Returns:
            The name of the connector's protocol family.
        """

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Expose the address for this connector.

        Returns:
            The endpoint root used for requests.
        """


class ModelConnector(ABC):
    @abstractmethod
    def list_models(self) -> Sequence[ModelInfo]:
        """Discover the available models.

        Returns:
            Metadata about models available through this connector.
        """

    @abstractmethod
    def get_model(self, *, model_id: str | None = None) -> Model:
        """Resolve a model through this connector.

        Args:
            model_id: Identifier to resolve, or None to use the connector's default.

        Returns:
            The model selected by the connector.
        """


class ToolConnector(ABC):
    @abstractmethod
    def get_toolsets(self) -> Sequence[AbstractToolset]:
        """Discover the available tools.

        Returns:
            The toolsets exposed by this connector.
        """
