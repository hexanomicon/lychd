# ruff: noqa: INP001 - A build script that the Containerfile runs, not part of a package.
"""Write the license text of every installed package into one notices file.

The Containerfile runs this in the builder stage against the virtual environment it just built, so the
notices always match the packages that the image ships. It uses only the standard library.

Usage: python third_party_notices.py OUTPUT_FILE
"""

from __future__ import annotations

import sys
from importlib import metadata
from pathlib import Path

LICENSE_NAMES = ("licen", "copying", "notice", "copyright")


def license_files(distribution: metadata.Distribution) -> list[str]:
    """Return the text of each license-like file in a distribution.

    Args:
        distribution (metadata.Distribution): An installed package.

    Returns:
        list[str]: One entry per license, copying or notice file.
    """
    texts: list[str] = []
    for file in distribution.files or []:
        name = Path(file.name).name.lower()
        if name.startswith(LICENSE_NAMES) and "dist-info" in str(file):
            texts.append(Path(str(distribution.locate_file(file))).read_text(encoding="utf-8", errors="replace"))
    return texts


def render() -> str:
    """Describe every installed package with its license and the license texts it ships.

    Returns:
        str: The notices, packages sorted by name.
    """
    sections: list[str] = []
    for distribution in sorted(metadata.distributions(), key=lambda item: item.metadata["Name"].lower()):
        name = distribution.metadata["Name"]
        license_name = (
            distribution.metadata.get("License-Expression") or distribution.metadata.get("License") or "unknown"
        )
        header = (
            f"{name} {distribution.version}\nLicense: {license_name.splitlines()[0] if license_name else 'unknown'}"
        )
        sections.append("\n\n".join([header, *license_files(distribution)]))
    return ("\n\n" + "=" * 78 + "\n\n").join(sections) + "\n"


def main(arguments: list[str]) -> int:
    """Write the notices to the file named on the command line.

    Args:
        arguments (list[str]): Command-line arguments without the program name.

    Returns:
        int: Exit code.
    """
    if len(arguments) != 1:
        sys.stderr.write("Usage: python third_party_notices.py OUTPUT_FILE\n")
        return 2
    Path(arguments[0]).write_text(render(), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
