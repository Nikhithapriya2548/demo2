"""Workflow execution runtime state."""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.enums import WorkflowExecutionStatus


class WorkflowExecution(Base, TimestampMixin):
    """Tracks workflow progress for a production order."""

    __tablename__ = "workflow_executions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    production_order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("production_orders.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cable_workflow_templates.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[WorkflowExecutionStatus] = mapped_column(
        default=WorkflowExecutionStatus.PENDING,
        nullable=False,
        index=True,
    )
    current_step_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    context: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    production_order: Mapped["ProductionOrder"] = relationship(
        "ProductionOrder",
        back_populates="workflow_execution",
    )
    template: Mapped["CableWorkflowTemplate"] = relationship(
        "CableWorkflowTemplate",
        back_populates="executions",
    )
