"""Typed handles for local and remote animator runtimes."""

from abc import ABC, abstractmethod

from lychd.config.runes.base import RuneConfig
from lychd.domain.animation.connectors import Connector
from lychd.domain.animation.schemas.runes import PortalConfig, SoulstoneConfig


class Animator[C: Connector, R: RuneConfig](ABC):
    @property
    @abstractmethod
    def rune(self) -> R:
        """Expose the configuration for this runtime.

        Returns:
            The validated rune used to build the runtime handle.
        """

    @property
    @abstractmethod
    def name(self) -> str:
        """Expose the runtime name.

        Returns:
            The name assigned to this runtime.
        """

    @property
    def id(self) -> str:
        """Provide the default runtime identifier.

        Returns:
            The runtime name.
        """
        return self.name

    @property
    @abstractmethod
    def connector(self) -> C:
        """Expose access to this runtime.

        Returns:
            The connector used to interact with this runtime.
        """


class Soulstone[C: Connector, R: SoulstoneConfig](Animator[C, R]):
    """An animator whose runtime is managed locally."""


class Portal[C: Connector, R: PortalConfig](Animator[C, R]):
    """An animator backed by a remote service."""
