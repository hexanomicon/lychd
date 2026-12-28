"""Create the PostgreSQL tables used by litestar-queues 0.16.2."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

from lychd.db.grants import grant_runtime_access

revision = "0001_queue_tables"
down_revision = None
branch_labels = None
depends_on = None


QUEUE_TABLES = ("queue_task", "queue_task_event_history", "queue_maintenance", "queue_task_reservation")


def upgrade() -> None:
    """Create the queue tables, constraints and worker lookup indexes, then open each to the runtime role."""
    op.create_table(
        "queue_task",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("task_name", sa.String(500), nullable=False),
        sa.Column("task_args", postgresql.JSONB(), nullable=False),
        sa.Column("task_kwargs", postgresql.JSONB(), nullable=False),
        sa.Column("queue", sa.String(255), nullable=False),
        sa.Column("execution_backend", sa.String(255), nullable=False),
        sa.Column("execution_profile", sa.String(255)),
        sa.Column("execution_ref", sa.String(1000)),
        sa.Column("worker_id", sa.String(255)),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("priority", sa.Integer(), nullable=False),
        sa.Column("max_retries", sa.Integer(), nullable=False),
        sa.Column("retry_count", sa.Integer(), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("queued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("heartbeat_at", sa.DateTime(timezone=True)),
        sa.Column("dispatch_checked_at", sa.DateTime(timezone=True)),
        sa.Column("result", postgresql.JSONB()),
        sa.Column("error", sa.Text()),
        sa.Column("task_key", sa.String(500)),
        sa.Column("metadata", postgresql.JSONB(), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_queue_task"),
        sa.UniqueConstraint("task_key", name="uq_queue_task_task_key"),
    )
    op.create_index("ix_queue_task_created", "queue_task", ["created_at", "id"])
    op.create_index(
        "ix_queue_task_dispatch_repair",
        "queue_task",
        ["execution_backend", "status", "dispatch_checked_at", "created_at", "id"],
    )
    op.create_index("ix_queue_task_execution", "queue_task", ["status", "execution_ref"])
    op.create_index("ix_queue_task_heartbeat", "queue_task", ["status", "heartbeat_at"])
    op.create_index("ix_queue_task_list", "queue_task", ["status", "queue", "created_at", "id"])
    op.create_index(
        "ix_queue_task_pending",
        "queue_task",
        ["status", "queue", "scheduled_at", "expires_at", "priority", "queued_at", "created_at"],
    )

    op.create_table(
        "queue_task_event_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.String(64), nullable=False),
        sa.Column("event_type", sa.String(255), nullable=False),
        sa.Column("task_id", sa.String(64)),
        sa.Column("task_name", sa.String(500)),
        sa.Column("queue", sa.String(255)),
        sa.Column("worker_id", sa.String(255)),
        sa.Column("execution_backend", sa.String(255)),
        sa.Column("execution_profile", sa.String(255)),
        sa.Column("actor_type", sa.String(255)),
        sa.Column("actor_id", sa.String(255)),
        sa.Column("level", sa.String(32)),
        sa.Column("message", sa.Text()),
        sa.Column("stage", sa.String(255)),
        sa.Column("scope", sa.String(255)),
        sa.Column("scope_key", sa.String(500)),
        sa.Column("actor", sa.String(500)),
        sa.Column("entity", sa.String(500)),
        sa.Column("detail_json", postgresql.JSONB(), nullable=False),
        sa.Column("progress_current", sa.Float()),
        sa.Column("progress_total", sa.Float()),
        sa.Column("progress_percent", sa.Float()),
        sa.Column("duration_ms", sa.Float()),
        sa.Column("sequence", sa.Integer()),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_queue_task_event_history"),
        sa.UniqueConstraint("event_id", name="uq_queue_task_event_history_event_id"),
    )
    op.create_index("ix_queue_task_event_history_actor_id", "queue_task_event_history", ["actor_id", "occurred_at"])
    op.create_index("ix_queue_task_event_history_entity", "queue_task_event_history", ["entity", "occurred_at"])
    op.create_index("ix_queue_task_event_history_event_type", "queue_task_event_history", ["event_type", "occurred_at"])
    op.create_index("ix_queue_task_event_history_occurred_at", "queue_task_event_history", ["occurred_at"])
    op.create_index("ix_queue_task_event_history_scope_key", "queue_task_event_history", ["scope_key", "occurred_at"])
    op.create_index(
        "ix_queue_task_event_history_task_id", "queue_task_event_history", ["task_id", "sequence", "occurred_at"]
    )
    op.create_index("ix_queue_task_event_history_task_name", "queue_task_event_history", ["task_name", "occurred_at"])

    op.create_table(
        "queue_maintenance",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("token", sa.String(255), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_queue_maintenance"),
        sa.UniqueConstraint("name", name="uq_queue_maintenance_name"),
    )

    op.create_table(
        "queue_task_reservation",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("identity_key", sa.String(500), nullable=False),
        sa.Column("task_id", sa.String(64), nullable=False),
        sa.Column("task_name", sa.String(500), nullable=False),
        sa.Column("sa_orm_sentinel", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_queue_task_reservation"),
        sa.UniqueConstraint("identity_key", name="uq_queue_task_reservation_identity_key"),
    )

    # The tables and their grants commit together, so a failed migration leaves the runtime role no access.
    for table in QUEUE_TABLES:
        grant_runtime_access(table)


def downgrade() -> None:
    """Drop the queue tables and their indexes."""
    op.drop_table("queue_task_reservation")
    op.drop_table("queue_maintenance")
    op.drop_table("queue_task_event_history")
    op.drop_table("queue_task")
