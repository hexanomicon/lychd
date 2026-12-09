"""Submit a worker probe or retrieve its persisted result by task ID."""

from __future__ import annotations

import asyncio
import json
from typing import TYPE_CHECKING

import click
from litestar_queues import QueuePlugin

from lychd.server.jobs import probe_worker

if TYPE_CHECKING:
    from uuid import UUID

    from litestar import Litestar


@click.command("worker-probe", help="Queue a worker probe, or read its stored status and result by task ID.")
@click.argument("task_id", required=False, type=click.UUID)
def worker_probe(app: Litestar, task_id: UUID | None) -> None:
    """Queue a probe and print its ID, or look up a previous probe by ID.

    Args:
        app (Litestar): Application whose PostgreSQL queue receives the probe.
        task_id (UUID | None): Existing probe ID to inspect, or None to enqueue a probe.

    Raises:
        click.ClickException: PostgreSQL is disabled or the probe does not exist.
    """
    try:
        plugin = app.plugins.get(QueuePlugin)
    except KeyError:
        msg = "Configure PostgreSQL to use the worker probe."
        raise click.ClickException(msg) from None
    click.echo(asyncio.run(_probe(plugin, task_id)))


async def _probe(plugin: QueuePlugin, task_id: UUID | None) -> str:
    """Enqueue a probe or read its status using a short-lived producer connection.

    Args:
        plugin (QueuePlugin): Configured PostgreSQL queue plugin from the CLI application.
        task_id (UUID | None): Probe to look up, or None to submit a new one.

    Returns:
        str: New task ID or JSON containing the stored probe status and result.

    Raises:
        click.ClickException: No worker probe matches the supplied ID.
    """
    async with plugin.get_service() as service:
        if task_id is None:
            probe = await service.enqueue(probe_worker)
            return str(probe.id)
        record = await service.get_task(task_id)
        if record is None or record.task_name != probe_worker.name:
            msg = f"Worker probe {task_id} was not found."
            raise click.ClickException(msg)
        return json.dumps({"status": record.status, "result": record.result})
