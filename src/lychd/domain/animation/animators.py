"""Typed handles for local and remote animator runtimes."""

from abc import ABC, abstractmethod

from lychd.config.runes.base import RuneConfig
from lychd.domain.animation.connectors import Connector
from lychd.domain.animation.schemas.runes.animators import PortalConfig, SoulstoneConfig


class Animator[C: Connector, R: RuneConfig](ABC):
    @property
    @abstractmethod
    def rune(self) -> R:
        """Return the validated configuration this handle came from."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Return the runtime name."""

    @property
    def id(self) -> str:
        """Use the runtime name as its default identifier."""
        return self.name

    @property
    @abstractmethod
    def connector(self) -> C:
        """Return the connector for this runtime."""


class Soulstone[C: Connector, R: SoulstoneConfig](Animator[C, R]):
    """An animator whose runtime is managed locally."""


class Portal[C: Connector, R: PortalConfig](Animator[C, R]):
    """An animator backed by a remote service."""
