"""List the trusted native programs that Settings and Vessel can select."""

from typing import Final

# These programs only produce output. Commands that open paths need runtime confinement.
COMMAND_CATALOG: Final = {
    "echo": "Print arguments.",
    "pwd": "Print the working directory.",
    "true": "Exit successfully.",
}
