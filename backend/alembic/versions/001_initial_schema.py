"""Initial database schema for Cable Automation Workflow Simulator."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

user_role = postgresql.ENUM("admin", "engineer", "operator", "viewer", name="user_role", create_type=False)
order_status = postgresql.ENUM(
    "draft", "scheduled", "in_progress", "completed", "cancelled", "on_hold",
    name="order_status", create_type=False,
)
order_priority = postgresql.ENUM("low", "normal", "high", "urgent", name="order_priority", create_type=False)
machine_type = postgresql.ENUM(
    "extruder", "strander", "armoring", "jacketing", "capstan", "tester", "spooler",
    name="machine_type", create_type=False,
)
machine_status = postgresql.ENUM(
    "idle", "running", "maintenance", "fault", "offline",
    name="machine_status", create_type=False,
)
workflow_step_type = postgresql.ENUM(
    "extrusion", "stranding", "armoring", "jacketing", "testing", "spooling",
    name="workflow_step_type", create_type=False,
)
workflow_step_status = postgresql.ENUM(
    "pending", "in_progress", "completed", "skipped", "failed",
    name="workflow_step_status", create_type=False,
)
log_level = postgresql.ENUM(
    "debug", "info", "warning", "error", "critical",
    name="log_level", create_type=False,
)
simulation_event_type = postgresql.ENUM(
    "started", "tick", "node_state", "metric", "completed", "error", "stopped",
    name="simulation_event_type", create_type=False,
)
report_type = postgresql.ENUM(
    "production_summary", "quality", "simulation", "efficiency", "daily",
    name="report_type", create_type=False,
)
alarm_severity = postgresql.ENUM(
    "info", "warning", "critical", "emergency",
    name="alarm_severity", create_type=False,
)


def upgrade() -> None:
    bind = op.get_bind()
    user_role.create(bind, checkfirst=True)
    order_status.create(bind, checkfirst=True)
    order_priority.create(bind, checkfirst=True)
    machine_type.create(bind, checkfirst=True)
    machine_status.create(bind, checkfirst=True)
    workflow_step_type.create(bind, checkfirst=True)
    workflow_step_status.create(bind, checkfirst=True)
    log_level.create(bind, checkfirst=True)
    simulation_event_type.create(bind, checkfirst=True)
    report_type.create(bind, checkfirst=True)
    alarm_severity.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=128), nullable=False),
        sa.Column("role", user_role, nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)
    op.create_index(op.f("ix_users_username"), "users", ["username"], unique=True)

    op.create_table(
        "cable_types",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("conductor_count", sa.Integer(), nullable=False),
        sa.Column("diameter_mm", sa.Numeric(precision=8, scale=3), nullable=False),
        sa.Column("insulation_type", sa.String(length=64), nullable=False),
        sa.Column("voltage_rating_kv", sa.Numeric(precision=6, scale=2), nullable=False),
        sa.Column("max_length_m", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_cable_types_code"), "cable_types", ["code"], unique=True)

    op.create_table(
        "machines",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("machine_type", machine_type, nullable=False),
        sa.Column("status", machine_status, nullable=False),
        sa.Column("location", sa.String(length=64), nullable=False),
        sa.Column("capacity_m_per_min", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_machines_code"), "machines", ["code"], unique=True)
    op.create_index(op.f("ix_machines_machine_type"), "machines", ["machine_type"], unique=False)

    op.create_table(
        "production_orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_number", sa.String(length=32), nullable=False),
        sa.Column("cable_type_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("created_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quantity_m", sa.Integer(), nullable=False),
        sa.Column("status", order_status, nullable=False),
        sa.Column("priority", order_priority, nullable=False),
        sa.Column("requested_delivery_date", sa.Date(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cable_type_id"], ["cable_types.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_production_orders_cable_type_id"), "production_orders", ["cable_type_id"], unique=False)
    op.create_index(op.f("ix_production_orders_created_by_user_id"), "production_orders", ["created_by_user_id"], unique=False)
    op.create_index(op.f("ix_production_orders_order_number"), "production_orders", ["order_number"], unique=True)
    op.create_index(op.f("ix_production_orders_status"), "production_orders", ["status"], unique=False)

    op.create_table(
        "workflow_steps",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("production_order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("machine_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("sequence_order", sa.Integer(), nullable=False),
        sa.Column("step_type", workflow_step_type, nullable=False),
        sa.Column("status", workflow_step_status, nullable=False),
        sa.Column("planned_duration_min", sa.Numeric(precision=8, scale=2), nullable=False),
        sa.Column("actual_duration_min", sa.Numeric(precision=8, scale=2), nullable=True),
        sa.Column("parameters", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("production_order_id", "sequence_order", name="uq_order_step_sequence"),
    )
    op.create_index(op.f("ix_workflow_steps_machine_id"), "workflow_steps", ["machine_id"], unique=False)
    op.create_index(op.f("ix_workflow_steps_production_order_id"), "workflow_steps", ["production_order_id"], unique=False)

    op.create_table(
        "machine_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("machine_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("production_order_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("level", log_level, nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("logged_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_machine_logs_level"), "machine_logs", ["level"], unique=False)
    op.create_index(op.f("ix_machine_logs_logged_at"), "machine_logs", ["logged_at"], unique=False)
    op.create_index(op.f("ix_machine_logs_machine_id"), "machine_logs", ["machine_id"], unique=False)
    op.create_index(op.f("ix_machine_logs_production_order_id"), "machine_logs", ["production_order_id"], unique=False)

    op.create_table(
        "simulation_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("production_order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workflow_step_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("event_type", simulation_event_type, nullable=False),
        sa.Column("sim_time", sa.Numeric(precision=12, scale=4), nullable=False),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workflow_step_id"], ["workflow_steps.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_simulation_logs_event_type"), "simulation_logs", ["event_type"], unique=False)
    op.create_index(op.f("ix_simulation_logs_production_order_id"), "simulation_logs", ["production_order_id"], unique=False)
    op.create_index(op.f("ix_simulation_logs_recorded_at"), "simulation_logs", ["recorded_at"], unique=False)
    op.create_index(op.f("ix_simulation_logs_workflow_step_id"), "simulation_logs", ["workflow_step_id"], unique=False)

    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("production_order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("generated_by_user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("report_type", report_type, nullable=False),
        sa.Column("title", sa.String(length=256), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("content", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False),
        sa.Column("generated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["generated_by_user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_reports_generated_at"), "reports", ["generated_at"], unique=False)
    op.create_index(op.f("ix_reports_generated_by_user_id"), "reports", ["generated_by_user_id"], unique=False)
    op.create_index(op.f("ix_reports_production_order_id"), "reports", ["production_order_id"], unique=False)
    op.create_index(op.f("ix_reports_report_type"), "reports", ["report_type"], unique=False)

    op.create_table(
        "alarms",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("machine_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("production_order_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("severity", alarm_severity, nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("is_acknowledged", sa.Boolean(), nullable=False),
        sa.Column("acknowledged_by_user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("triggered_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["acknowledged_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["production_order_id"], ["production_orders.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_alarms_code"), "alarms", ["code"], unique=False)
    op.create_index(op.f("ix_alarms_machine_id"), "alarms", ["machine_id"], unique=False)
    op.create_index(op.f("ix_alarms_production_order_id"), "alarms", ["production_order_id"], unique=False)
    op.create_index(op.f("ix_alarms_severity"), "alarms", ["severity"], unique=False)
    op.create_index(op.f("ix_alarms_triggered_at"), "alarms", ["triggered_at"], unique=False)


def downgrade() -> None:
    op.drop_table("alarms")
    op.drop_table("reports")
    op.drop_table("simulation_logs")
    op.drop_table("machine_logs")
    op.drop_table("workflow_steps")
    op.drop_table("production_orders")
    op.drop_table("machines")
    op.drop_table("cable_types")
    op.drop_table("users")

    bind = op.get_bind()
    alarm_severity.drop(bind, checkfirst=True)
    report_type.drop(bind, checkfirst=True)
    simulation_event_type.drop(bind, checkfirst=True)
    log_level.drop(bind, checkfirst=True)
    workflow_step_status.drop(bind, checkfirst=True)
    workflow_step_type.drop(bind, checkfirst=True)
    machine_status.drop(bind, checkfirst=True)
    machine_type.drop(bind, checkfirst=True)
    order_priority.drop(bind, checkfirst=True)
    order_status.drop(bind, checkfirst=True)
    user_role.drop(bind, checkfirst=True)
