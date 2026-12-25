"""Describe changes to registered services, and the interface each service manager implements."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol


class RegistrationError(Exception):
    """The service manager rejected a change or cannot be reached."""


class ServicesRunningError(RegistrationError):
    """Definitions cannot change while their services run, because the two would no longer match.

    Attributes:
        services (list[str]): Names of the running services.
    """

    def __init__(self, services: list[str]) -> None:
        """Record what has to stop first.

        Args:
            services (list[str]): Names of the running services.
        """
        super().__init__(f"Services are running: {', '.join(services)}")
        self.services = services


class Change(Enum):
    """What applying a set of definitions does to one file."""

    CREATED = "registered"
    CHANGED = "changed"
    PRESENT = "already present"
    REMOVED = "removed"


@dataclass(frozen=True)
class Registration:
    """One service definition and its state before the change.

    Attributes:
        path (Path): Definition file in the service manager's search path.
        service (str): Name that starts, stops and inspects the service.
        change (Change): Effect of applying the new set.
        running (bool): Whether the service was active when the plan was made.
    """

    path: Path
    service: str
    change: Change
    running: bool


class ServiceRegistrar(Protocol):
    """Keep the registered definitions equal to one generated set."""

    def plan(self, files: Mapping[str, str]) -> list[Registration]:
        """Compare a generated set with the registered one without changing anything.

        Args:
            files (Mapping[str, str]): Definition contents keyed by file name. Empty removes every service.

        Returns:
            list[Registration]: Every file in either set, in name order.

        Raises:
            FileExistsError: The managed location holds files LychD did not create.
            RegistrationError: The service manager cannot be reached.
            OSError: The registered files cannot be read.
        """
        ...

    def apply(self, files: Mapping[str, str], *, force_stop: bool) -> list[Registration]:
        """Replace the registered set while none of its services run.

        Args:
            files (Mapping[str, str]): Definition contents keyed by file name. Empty removes every service.
            force_stop (bool): Stop running services first instead of refusing. They stay stopped.

        Returns:
            list[Registration]: The plan that was applied, with the services that were running before.

        Raises:
            FileExistsError: The managed location holds files LychD did not create.
            ServicesRunningError: A service is running and force_stop is False. Nothing was changed.
            RegistrationError: The change failed. The previous definitions are back in place.
            OSError: A file cannot be read, written or replaced.
        """
        ...
