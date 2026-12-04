"""The runtime contract for configured runes."""

from typing import Protocol, runtime_checkable

from lychd.config.runes.base import RuneConfig


@runtime_checkable
class Runic[T: RuneConfig](Protocol):
    """A runtime object that exposes the rune it was built from."""

    @property
    def rune(self) -> T:
        """Expose the runtime's configuration.

        Returns:
            The validated rune used to configure this runtime.
        """
        ...
