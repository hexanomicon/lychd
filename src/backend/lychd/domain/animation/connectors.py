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
    """The endpoint and protocol shared by animator connectors."""

    @property
    @abstractmethod
    def kind(self) -> str:
        """Identify the connector protocol. TODO this might be substituted with capability or smth.

        Returns:
            str: The name of the connector's protocol family.
        """

    @property
    @abstractmethod
    def base_url(self) -> str:
        """Expose the address for this connector.

        Returns:
            str: The endpoint root used for requests.
        """


class ModelConnector(ABC):
    """Model discovery and selection for an animator endpoint."""

    @abstractmethod
    def list_models(self) -> Sequence[ModelInfo]:
        """Discover the available models.

        Returns:
            Sequence[ModelInfo]: Metadata for the models reported by the connector.
        """

    @abstractmethod
    def get_model(self, *, model_id: str | None = None) -> Model:
        """Resolve a model through this connector.

        Args:
            model_id (str | None): The model identifier, or None to use the connector's default.

        Returns:
            Model: The model selected by the connector.
        """


class ToolConnector(ABC):
    """Access to the toolsets exposed by an animator endpoint."""

    @abstractmethod
    def get_toolsets(self) -> Sequence[AbstractToolset]:
        """Discover the available tools.

        Returns:
            Sequence[AbstractToolset]: Toolsets available through this connector.
        """
