"""Operator diagnostics run by the external PostgreSQL worker."""

from uuid import UUID

from litestar_queues import get_default_service, require_current_task_context, task


@task("lychd.worker.probe")
async def probe_worker() -> dict[str, str]:
    """Read the claimed task from the worker's own database connection.

    Returns:
        dict[str, str]: Persisted task and worker identifiers for this execution.

    Raises:
        RuntimeError: No worker service is bound or its task claim cannot be verified.
    """
    context = require_current_task_context()
    service = get_default_service()
    if service is None:
        msg = "The probe needs a running queue service."
        raise RuntimeError(msg)

    # Read the claim back from PostgreSQL so the probe reports the worker that owns it.
    record = await service.get_task(UUID(context.task_id))
    if record is None or not record.worker_id or record.worker_id != context.worker_id:
        msg = "The probe could not verify its worker's claim in PostgreSQL."
        raise RuntimeError(msg)
    return {"task_id": str(record.id), "worker_id": record.worker_id}
