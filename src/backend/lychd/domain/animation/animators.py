"""Typed handles for managed and external animator runtimes."""

from abc import ABC, abstractmethod

from lychd.config.runes.base import RuneConfig
from lychd.domain.animation.connectors import Connector
from lychd.domain.animation.runes import PortalConfig, SoulstoneConfig


class Animator[C: Connector, R: RuneConfig](ABC):
    """A runtime handle that pairs a connector with its validated rune."""

    @property
    @abstractmethod
    def rune(self) -> R:
        """Expose the configuration for this runtime.

        Returns:
            R: The validated rune used to build the runtime handle.
        """

    @property
    @abstractmethod
    def name(self) -> str:
        """Expose the runtime name.

        Returns:
            str: The assigned name that serves as the default `id`.
        """

    @property
    def id(self) -> str:
        """Provide the default runtime identifier.

        Returns:
            str: The value of `name`.
        """
        return self.name

    @property
    @abstractmethod
    def connector(self) -> C:
        """Expose access to this runtime.

        Returns:
            C: The connector bound to this runtime.
        """


class Soulstone[C: Connector, R: SoulstoneConfig](Animator[C, R]):
    """An animator whose inference container is managed by Reactor."""


class Portal[C: Connector, R: PortalConfig](Animator[C, R]):
    """An animator backed by an independently managed API on this host or elsewhere."""
