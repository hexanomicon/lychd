"""Print setup results with one set of colors across LychD commands."""

from collections.abc import Sequence
from enum import Enum

import click


class Status(Enum):
    """Outcome of one setup step. The value is its terminal color, or None for plain text."""

    CREATED = "green"
    CHANGED = "yellow"
    PRESENT = None
    BLOCKED = "red"
    NEEDS_ADMIN = "blue"
    DONE_AS_ADMIN = "magenta"


def echo_tree(title: str, rows: Sequence[tuple[Status, str]]) -> None:
    """Print a titled tree with one colored line per row. Nothing is printed without rows.

    Args:
        title (str): Heading, such as the directory that holds the rows.
        rows (Sequence[tuple[Status, str]]): Status and text of each line.
    """
    if not rows:
        return
    click.secho(title, bold=True)
    for index, (status, text) in enumerate(rows, start=1):
        branch = "└──" if index == len(rows) else "├──"
        click.echo(f"{branch} {click.style(text, fg=status.value)}")
