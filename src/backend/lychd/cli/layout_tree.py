"""Render a `LayoutReport` as a tree of resolved paths, with a label per path, a legend and a summary."""

from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import Final

import click

from lychd.system.layout import LayoutReport, PathInspection, StatusPathState

# One table drives the tree labels and the legend: label text and colour (None means plain).
STATUS_LABELS: Final[Mapping[StatusPathState, tuple[str, str | None]]] = {
    StatusPathState.PRESENT: ("Present", None),
    StatusPathState.MISSING: ("Missing", "yellow"),
    StatusPathState.BLOCKED: ("Blocked", "red"),
}

type _Node = dict[str, _Node]


def _label(inspection: PathInspection, *, color: bool) -> str:
    """Format one path's label, with its reason when blocked.

    Args:
        inspection (PathInspection): What was found at the path.
        color (bool): Whether to add ANSI colour.

    Returns:
        str: The label text.
    """
    text, fg = STATUS_LABELS[inspection.state]
    if inspection.reason:
        text = f"{text}: {inspection.reason}"
    return click.style(text, fg=fg) if color and fg else text


def _tree_lines(node: _Node, prefix: str, base: Path) -> list[tuple[str, Path]]:
    """Draw the branches below one folder.

    Args:
        node (_Node): Child names of this folder, each with its own children.
        prefix (str): Indentation inherited from the ancestors.
        base (Path): Absolute path of this folder.

    Returns:
        list[tuple[str, Path]]: Each drawn line with the absolute path it stands for.
    """
    lines: list[tuple[str, Path]] = []
    names = list(node)
    for index, name in enumerate(names):
        last = index == len(names) - 1
        lines.append((f"{prefix}{'└── ' if last else '├── '}{name}/", base / name))
        lines += _tree_lines(node[name], prefix + ("    " if last else "│   "), base / name)
    return lines


def render_status(report: LayoutReport, *, color: bool) -> str:
    """Render the status tree, legend, summary and database storage lines.

    Args:
        report (LayoutReport): Result of `LayoutService.status()`.
        color (bool): Whether to add ANSI colour; labels carry the meaning either way.

    Returns:
        str: The full report, ending without a newline.
    """
    found = {spec.path: inspection for spec, inspection in report.entries}
    roots = list(dict.fromkeys(report.roots))  # macOS shares the config and data root
    trees: dict[Path, _Node] = {root: {} for root in roots}
    for path in found:
        # The deepest containing root owns a path, so the Windows cache under local data is its own tree.
        root = max((root for root in roots if path.is_relative_to(root)), key=lambda root: len(root.parts))
        node = trees[root]
        for part in path.relative_to(root).parts:
            node = node.setdefault(part, {})

    lines: list[tuple[str, Path]] = []
    for root in roots:
        lines += [(str(root), root), *_tree_lines(trees[root], "", root)]
    width = max(len(text) for text, _ in lines) + 2
    out = [f"{text.ljust(width)}{_label(found[path], color=color)}" if path in found else text for text, path in lines]

    legend = " · ".join(click.style(text, fg=fg) if color and fg else text for text, fg in STATUS_LABELS.values())
    counts = Counter(inspection.state for inspection in found.values())
    summary = " · ".join(
        f"{counts[state]} {STATUS_LABELS[state][0].lower()}" for state in STATUS_LABELS if counts[state]
    )
    snapshots = "available" if report.supports_snapshots else "not available"
    database = f"Database filesystem: {report.database_filesystem or 'unknown'} · snapshots {snapshots}"
    out += ["", legend, summary, "", database]
    return "\n".join(out)
