"""Define the `lychd uninstall` command."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

import click

from lychd.cli.install import refuse_root, show_admin_steps

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

    from lychd.cli.output import Status
    from lychd.system.layout.uninstall import UninstallPlan
    from lychd.system.services.registration import Registration
    from lychd.system.services.systemd import SystemdRegistrar


@click.command()
@click.option("--yes", is_flag=True, help="Skip the confirmation. Every safety check still applies.")
@click.option("--keep-cache", is_flag=True, help="Keep the cache.")
@click.option("--keep-compositions", is_flag=True, help="Keep the installed Compositions.")
@click.option("--keep-config", is_flag=True, help="Keep lychd.toml, the Runes and the bind approvals.")
@click.option("--keep-core", is_flag=True, help="Keep the editable source mirror.")
@click.option("--keep-database", is_flag=True, help="Keep the PostgreSQL data.")
@click.option("--keep-snapshots", is_flag=True, help="Keep the database snapshots.")
@click.option("--delete-lab", is_flag=True, help="Also delete the working files in lab/, which are kept by default.")
def uninstall(*, yes: bool, delete_lab: bool, **keep: bool) -> None:
    """Unregister the services and delete LychD's files, including the database and configuration.

    The working files in lab/, Podman secrets, images, external databases and files that LychD does not
    manage stay in place. Nothing changes while LychD is running.

    Args:
        yes (bool): Skip the confirmation.
        delete_lab (bool): Delete the working files too.
        keep (bool): One flag per group of files to keep.

    Raises:
        click.ClickException: The platform is unsupported, the command runs as root, LychD is running, a
            path is unsafe to delete, or the services cannot be unregistered.
        SystemExit: Exit code 1 when something remains or a step needs an administrator.
    """
    from lychd.system.constants import PATH_REACTOR_DIR
    from lychd.system.layout import UninstallScope
    from lychd.system.layout.filesystems import default_filesystem
    from lychd.system.layout.uninstall import plan_uninstall, remove_targets
    from lychd.system.paths import get_paths
    from lychd.system.services.systemd import SystemdRegistrar

    if sys.platform != "linux":
        message = "Uninstall supports only Linux with systemd so far."
        raise click.ClickException(message)
    refuse_root("uninstall")

    roots = get_paths()
    filesystem = default_filesystem()
    private = roots.data / PATH_REACTOR_DIR
    scopes = {UninstallScope(name.removeprefix("keep_")) for name, chosen in keep.items() if chosen}
    chosen_flags = {**keep, "delete_lab": delete_lab, "yes": yes}
    options = [f"--{name.replace('_', '-')}" for name, chosen in chosen_flags.items() if chosen]
    if not delete_lab:
        scopes.add(UninstallScope.LAB)

    registrar = SystemdRegistrar(roots.config.parent)
    registrations = _registrations(registrar)
    plan = plan_uninstall(filesystem, roots, scopes)
    _refuse_unsafe(plan, private, options)
    if plan.targets or registrations:
        _show_plan(plan, registrar.directory, registrations)
        if not yes:
            click.confirm("Delete these files permanently?", abort=True)
    _unregister(registrar)

    report = remove_targets(filesystem, roots, plan.targets)
    for problem in report.problems:
        click.secho(f"Not deleted: {problem}", fg="red", err=True)
    show_admin_steps(report.steps, private, "uninstall", *options)
    if report.problems or report.steps:
        sys.exit(1)
    if not (plan.targets or registrations or report.removed):
        click.echo("Nothing to uninstall.")
        return
    click.secho("LychD is uninstalled.", fg="green")
    for root in dict.fromkeys(roots):
        if root.is_dir() and any(root.iterdir()) and not any(path.is_relative_to(root) for path in plan.kept):
            click.echo(f"{root} still holds files that LychD does not manage.")


def _refuse_unsafe(plan: UninstallPlan, private: Path, options: Sequence[str]) -> None:
    """Stop before any change if a path is unsafe to delete or belongs to another user.

    Args:
        plan (UninstallPlan): Checked plan.
        private (Path): The `reactor/` folder, where the administrator script belongs.
        options (Sequence[str]): Flags of this run, repeated in the instructions.

    Raises:
        click.ClickException: A path is unsafe to delete.
        SystemExit: Exit code 1 when an administrator must act first.
    """
    if plan.problems:
        lines = "\n".join(click.style(f"  {problem}", fg="red") for problem in plan.problems)
        message = f"Nothing was deleted.\n{lines}"
        raise click.ClickException(message)
    if plan.steps:
        click.echo("Nothing was deleted.")
        show_admin_steps(plan.steps, private, "uninstall", *options)
        sys.exit(1)


def _unregister(registrar: SystemdRegistrar) -> None:
    """Remove the registered services. Does nothing if bind registered none.

    Args:
        registrar (SystemdRegistrar): Registrar for the current user.

    Raises:
        click.ClickException: A service started in the meantime or could not be unregistered.
    """
    from lychd.system.services.registration import RegistrationError

    if not registrar.directory.exists():
        _registrations(registrar)  # Only checks again that nothing started during the confirmation.
        return
    try:
        registrar.apply({}, force_stop=False)
    except (OSError, RegistrationError) as error:
        message = f"The services could not be unregistered, so no files were deleted: {error}"
        raise click.ClickException(message) from None


def _registrations(registrar: SystemdRegistrar) -> list[Registration]:
    """List the registered services, and stop if any of them is running.

    Args:
        registrar (SystemdRegistrar): Registrar for the current user.

    Returns:
        list[Registration]: Registered definitions, empty if bind registered nothing.

    Raises:
        click.ClickException: A service is running or the services cannot be inspected.
    """
    from lychd.system.services.registration import RegistrationError

    registered = registrar.directory.exists() or registrar.directory.is_symlink()
    registrations: list[Registration] = []
    running: list[str] = []
    try:
        registrations = registrar.plan({}) if registered else []
        # Also finds a service that still runs after someone deleted its Quadlet file.
        running = registrar.running_containers()
    except (OSError, RegistrationError) as error:
        # Without registrations, uninstall also works where systemd is unavailable.
        if registered:
            message = f"Nothing was changed. The registered services cannot be checked: {error}"
            raise click.ClickException(message) from None
    if running:
        message = (
            f"LychD is running: {', '.join(running)}. Nothing was changed.\n"
            f"Stop it with: systemctl --user stop {' '.join(running)}"
        )
        raise click.ClickException(message)
    return registrations


def _show_plan(plan: UninstallPlan, directory: Path, registrations: Sequence[Registration]) -> None:
    """Print what will be deleted and what stays.

    Args:
        plan (UninstallPlan): Checked plan.
        directory (Path): Folder with the registered service definitions.
        registrations (Sequence[Registration]): Services to unregister.
    """
    from lychd.cli.output import Status, echo_tree
    from lychd.system.layout import UninstallScope

    trees: dict[Path, list[tuple[Status, str]]] = {}
    width = max((len(str(target.path.relative_to(target.root))) for target in plan.targets), default=0)
    for target in plan.targets:
        name = str(target.path.relative_to(target.root))
        count = f"{target.files} {'file' if target.files == 1 else 'files'}"
        trees.setdefault(target.root, []).append(
            (Status.BLOCKED, f"{name:<{width}}  delete: {count}, about {_format_size(target.size)}")
        )
    for root, rows in trees.items():
        echo_tree(str(root), rows)
    echo_tree(
        f"{directory} (systemd user services)",
        [(Status.BLOCKED, f"{item.path.name}: unregister") for item in registrations],
    )
    echo_tree("Kept", [(Status.PRESENT, str(path)) for path in plan.kept])
    click.echo(
        f"Total: {sum(target.files for target in plan.targets)} files, "
        f"about {_format_size(sum(target.size for target in plan.targets))}. Podman secrets and images stay."
    )
    deleted = {target.scope for target in plan.targets}
    if UninstallScope.CONFIG in deleted and UninstallScope.DATABASE not in deleted:
        click.secho(
            "The kept database still needs its settings from lychd.toml. Use --keep-config to keep them if they "
            "were changed.",
            fg="yellow",
        )


def _format_size(size: int) -> str:
    """Format a number of bytes with a binary unit.

    Args:
        size (int): Number of bytes.

    Returns:
        str: Rounded size, such as `1.5 GiB`.
    """
    amount = float(size)
    for unit in ("B", "KiB", "MiB", "GiB"):
        if amount < 1024:  # noqa: PLR2004 - binary units.
            return f"{amount:.0f} {unit}" if unit == "B" else f"{amount:.1f} {unit}"
        amount /= 1024
    return f"{amount:.1f} TiB"
