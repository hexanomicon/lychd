"""The `Seeder` hook that install calls after the layout, to write `lychd.toml` and default Runes.

#17 ships only `NoSeeder`; #18 and #21 provide the seeder that writes files.
"""

from collections.abc import Sequence
from typing import Protocol

from lychd.system.layout.schemas import PathResult
from lychd.system.paths import SystemPaths


class Seeder(Protocol):
    """Fills missing default files and keeps the user's edits on reruns."""

    def seed(self, paths: SystemPaths) -> Sequence[PathResult]:
        """Write missing default files under the resolved roots.

        Args:
            paths (SystemPaths): Roots whose layout install has just prepared.

        Returns:
            Sequence[PathResult]: One result per file considered.
        """
        ...


class NoSeeder:
    """A seeder that writes nothing, until #18 and #21 provide the real one."""

    def seed(self, paths: SystemPaths) -> Sequence[PathResult]:  # noqa: ARG002 - Protocol method.
        """Write nothing.

        Args:
            paths (SystemPaths): Ignored.

        Returns:
            Sequence[PathResult]: Always empty.
        """
        return ()
