"""Render layout reports as a tree of resolved paths, with a label per path, a legend and a summary.

`render_status` draws a `LayoutReport` and `render_install` an `InstallReport`. Each command has
one table from outcome to label and colour, which drives both its tree labels and its legend.
"""

from collections import Counter
from collections.abc import Mapping
from enum import StrEnum
from pathlib import Path
from typing import Final

import click

from lychd.system.layout import InstallPathOutcome, InstallReport, LayoutReport, StatusPathState
from lychd.system.paths import SystemPaths

type _Labels[S: StrEnum] = Mapping[S, tuple[str, str | None]]
type _Node = dict[str, _Node]

# Label text and colour; None means plain.
STATUS_LABELS: Final[_Labels[StatusPathState]] = {
    StatusPathState.PRESENT: ("Present", None),
    StatusPathState.MISSING: ("Missing", "yellow"),
    StatusPathState.BLOCKED: ("Blocked", "red"),
}
INSTALL_LABELS: Final[_Labels[InstallPathOutcome]] = {
    InstallPathOutcome.CREATED: ("Created", "green"),
    InstallPathOutcome.CHANGED: ("Changed", "yellow"),
    InstallPathOutcome.ALREADY_PRESENT: ("Already present", None),
    InstallPathOutcome.NEEDS_ADMIN: ("Needs admin", "blue"),
    InstallPathOutcome.BLOCKED: ("Blocked", "red"),
}


def _style(text: str, fg: str | None, *, color: bool) -> str:
    """Colour text when colour is on and the label has a colour.

    Args:
        text (str): Text to show.
        fg (str | None): Click colour name, or None for plain.
        color (bool): Whether to add ANSI colour.

    Returns:
        str: The text, styled or plain.
    """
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


def _render[S: StrEnum](
    roots: SystemPaths, found: Mapping[Path, tuple[S, str | None]], labels: _Labels[S], *, color: bool
) -> list[str]:
    """Draw the tree, legend and summary for one command's results.

    Args:
        roots (SystemPaths): Roots the paths were resolved against.
        found (Mapping[Path, tuple[S, str | None]]): Each path's outcome and optional reason, parents first.
        labels (_Labels[S]): The command's label table.
        color (bool): Whether to add ANSI colour; labels carry the meaning either way.

    Returns:
        list[str]: Output lines.
    """
    root_list = list(dict.fromkeys(roots))  # macOS shares the config and data root
    trees: dict[Path, _Node] = {root: {} for root in root_list}
    for path in found:
        # The deepest containing root owns a path, so the Windows cache under local data is its own tree.
        root = max((root for root in root_list if path.is_relative_to(root)), key=lambda root: len(root.parts))
        node = trees[root]
        for part in path.relative_to(root).parts:
            node = node.setdefault(part, {})

    lines: list[tuple[str, Path]] = []
    for root in root_list:
        lines += [(str(root), root), *_tree_lines(trees[root], "", root)]
    width = max(len(text) for text, _ in lines) + 2
    out: list[str] = []
    for text, path in lines:
        if path not in found:
            out.append(text)
            continue
        outcome, reason = found[path]
        label, fg = labels[outcome]
        out.append(f"{text.ljust(width)}{_style(f'{label}: {reason}' if reason else label, fg, color=color)}")

    counts = Counter(outcome for outcome, _ in found.values())
    legend = " · ".join(_style(label, fg, color=color) for label, fg in labels.values())
    summary = " · ".join(f"{counts[outcome]} {labels[outcome][0].lower()}" for outcome in labels if counts[outcome])
    return [*out, "", legend, summary]


def render_status(report: LayoutReport, *, color: bool) -> str:
    """Render the status tree, legend, summary and database storage line.

    Args:
        report (LayoutReport): Result of `LayoutService.status()`.
        color (bool): Whether to add ANSI colour.

    Returns:
        str: The full report, ending without a newline.
    """
    found = {spec.path: (inspection.state, inspection.reason) for spec, inspection in report.entries}
    snapshots = "available" if report.supports_snapshots else "not available"
    database = f"Database filesystem: {report.database_filesystem or 'unknown'} · snapshots {snapshots}"
    return "\n".join([*_render(report.roots, found, STATUS_LABELS, color=color), "", database])


def render_install(report: InstallReport, *, color: bool) -> str:
    """Render the install tree, legend and summary.

    Args:
        report (InstallReport): Result of `LayoutService.install()`.
        color (bool): Whether to add ANSI colour.

    Returns:
        str: The full report, ending without a newline.
    """
    found = {result.path: (result.outcome, result.reason) for result in report.results}
    return "\n".join(_render(report.roots, found, INSTALL_LABELS, color=color))
