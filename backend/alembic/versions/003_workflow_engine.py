"""Workflow engine schema: templates, execution, extended step statuses."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "003_workflow_engine"
down_revision: Union[str, None] = "002_update_user_roles"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

workflow_step_kind = postgresql.ENUM(
    "process",
    "quality_inspection",
    "conditional",
    "rework",
    "scrap",
    "completion",
    name="workflow_step_kind",
    create_type=False,
)
workflow_execution_status = postgresql.ENUM(
    "pending",
    "running",
    "completed",
    "scrapped",
    "failed",
    "on_hold",
    name="workflow_execution_status",
    create_type=False,
)
workflow_step_outcome = postgresql.ENUM(
    "passed",
    "failed",
    "scrapped",
    "rework_required",
    name="workflow_step_outcome",
    create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    workflow_step_kind.create(bind, checkfirst=True)
    workflow_execution_status.create(bind, checkfirst=True)
    workflow_step_outcome.create(bind, checkfirst=True)

    op.execute("ALTER TYPE workflow_step_status ADD VALUE IF NOT EXISTS 'rework'")
    op.execute("ALTER TYPE workflow_step_status ADD VALUE IF NOT EXISTS 'scrapped'")

    op.create_table(
        "cable_workflow_templates",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("cable_type_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("entry_step_key", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cable_type_id"], ["cable_types.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cable_type_id", "version", name="uq_cable_workflow_template_version"),
    )
    op.create_index(
        op.f("ix_cable_workflow_templates_cable_type_id"),
        "cable_workflow_templates",
        ["cable_type_id"],
        unique=False,
    )

    op.create_table(
        "cable_workflow_step_templates",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("template_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("step_key", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("step_kind", workflow_step_kind, nullable=False),
        sa.Column("step_type", postgresql.ENUM(name="workflow_step_type", create_type=False), nullable=True),
        sa.Column("machine_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("sequence_order", sa.Integer(), nullable=False),
        sa.Column("planned_duration_min", sa.Numeric(8, 2), nullable=False),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("routing", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False),
        sa.Column("rework_target_step_key", sa.String(length=64), nullable=True),
        sa.Column("max_rework_attempts", sa.Integer(), nullable=False),
        sa.Column("inspection_criteria", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["template_id"], ["cable_workflow_templates.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("template_id", "step_key", name="uq_template_step_key"),
    )
    op.create_index(
        op.f("ix_cable_workflow_step_templates_template_id"),
        "cable_workflow_step_templates",
        ["template_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_cable_workflow_step_templates_step_kind"),
        "cable_workflow_step_templates",
        ["step_kind"],
        unique=False,
    )

    op.create_table(
        "workflow_executions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("production_order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("template_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", workflow_execution_status, nullable=False),
        sa.Column("current_step_key", sa.String(length=64), nullable=True),
        sa.Column("context", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["template_id"], ["cable_workflow_templates.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("production_order_id"),
    )
    op.create_index(
        op.f("ix_workflow_executions_production_order_id"),
        "workflow_executions",
        ["production_order_id"],
        unique=True,
    )
    op.create_index(
        op.f("ix_workflow_executions_status"),
        "workflow_executions",
        ["status"],
        unique=False,
    )

    op.add_column("workflow_steps", sa.Column("definition_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("workflow_steps", sa.Column("step_key", sa.String(length=64), nullable=True))
    op.add_column("workflow_steps", sa.Column("step_kind", workflow_step_kind, nullable=True))
    op.add_column("workflow_steps", sa.Column("outcome", workflow_step_outcome, nullable=True))
    op.add_column("workflow_steps", sa.Column("inspection_result", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column("workflow_steps", sa.Column("rework_attempt", sa.Integer(), server_default="0", nullable=False))
    op.alter_column("workflow_steps", "machine_id", existing_type=postgresql.UUID(as_uuid=True), nullable=True)
    op.alter_column(
        "workflow_steps",
        "step_type",
        existing_type=postgresql.ENUM(name="workflow_step_type", create_type=False),
        nullable=True,
    )
    op.create_foreign_key(
        "fk_workflow_steps_definition_id",
        "workflow_steps",
        "cable_workflow_step_templates",
        ["definition_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(op.f("ix_workflow_steps_definition_id"), "workflow_steps", ["definition_id"], unique=False)
    op.create_index(op.f("ix_workflow_steps_step_key"), "workflow_steps", ["step_key"], unique=False)
    op.create_index(op.f("ix_workflow_steps_step_kind"), "workflow_steps", ["step_kind"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_workflow_steps_step_kind"), table_name="workflow_steps")
    op.drop_index(op.f("ix_workflow_steps_step_key"), table_name="workflow_steps")
    op.drop_index(op.f("ix_workflow_steps_definition_id"), table_name="workflow_steps")
    op.drop_constraint("fk_workflow_steps_definition_id", "workflow_steps", type_="foreignkey")
    op.alter_column(
        "workflow_steps",
        "step_type",
        existing_type=postgresql.ENUM(name="workflow_step_type", create_type=False),
        nullable=False,
    )
    op.alter_column("workflow_steps", "machine_id", existing_type=postgresql.UUID(as_uuid=True), nullable=False)
    op.drop_column("workflow_steps", "rework_attempt")
    op.drop_column("workflow_steps", "inspection_result")
    op.drop_column("workflow_steps", "outcome")
    op.drop_column("workflow_steps", "step_kind")
    op.drop_column("workflow_steps", "step_key")
    op.drop_column("workflow_steps", "definition_id")

    op.drop_table("workflow_executions")
    op.drop_table("cable_workflow_step_templates")
    op.drop_table("cable_workflow_templates")

    bind = op.get_bind()
    workflow_step_outcome.drop(bind, checkfirst=True)
    workflow_execution_status.drop(bind, checkfirst=True)
    workflow_step_kind.drop(bind, checkfirst=True)
