"""Configure the external worker and its PostgreSQL queue from [server.jobs]."""

from __future__ import annotations

from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

if TYPE_CHECKING:
    from advanced_alchemy.extensions.litestar import SQLAlchemyAsyncConfig
    from litestar_queues import QueueConfig


class ServerJobsSettings(BaseModel):
    """Concurrency settings for a dedicated queue worker."""

    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)

    max_concurrency: int = Field(default=1, ge=1, description="Maximum tasks running at once in one worker process.")


def build_queue_config(settings: ServerJobsSettings, database: SQLAlchemyAsyncConfig) -> QueueConfig:
    """Use the server database for jobs consumed by a separate worker process.

    Args:
        settings (ServerJobsSettings): Concurrency limit for each worker.
        database (SQLAlchemyAsyncConfig): PostgreSQL configuration shared with the web application.

    Returns:
        QueueConfig: Local task execution with PostgreSQL worker notifications.
    """
    from litestar_queues import QueueConfig, WorkerConfig
    from litestar_queues.backends.advanced_alchemy import SQLAlchemyBackendConfig

    return QueueConfig(
        task_modules=("lychd.server.jobs",),
        queue_backend=SQLAlchemyBackendConfig(sqlalchemy_config=database, worker_wakeups=True),
        # Starting more HTTP processes must not start more job consumers.
        worker=WorkerConfig(placement="external", max_concurrency=settings.max_concurrency),
    )
