"""WorkflowStep ORM model."""

import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.enums import WorkflowStepKind, WorkflowStepOutcome, WorkflowStepStatus, WorkflowStepType


class WorkflowStep(Base, TimestampMixin):
    __tablename__ = "workflow_steps"
    __table_args__ = (
        UniqueConstraint("production_order_id", "sequence_order", name="uq_order_step_sequence"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    production_order_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("production_orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    definition_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cable_workflow_step_templates.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    step_key: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    step_kind: Mapped[WorkflowStepKind | None] = mapped_column(nullable=True, index=True)
    machine_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("machines.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    step_type: Mapped[WorkflowStepType | None] = mapped_column(nullable=True)
    status: Mapped[WorkflowStepStatus] = mapped_column(
        default=WorkflowStepStatus.PENDING,
        nullable=False,
    )
    outcome: Mapped[WorkflowStepOutcome | None] = mapped_column(nullable=True)
    planned_duration_min: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    actual_duration_min: Mapped[Decimal | None] = mapped_column(Numeric(8, 2), nullable=True)
    parameters: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    inspection_result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    rework_attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    production_order: Mapped["ProductionOrder"] = relationship(
        "ProductionOrder",
        back_populates="workflow_steps",
    )
    definition: Mapped["CableWorkflowStepTemplate | None"] = relationship(
        "CableWorkflowStepTemplate",
        back_populates="runtime_steps",
    )
    machine: Mapped["Machine | None"] = relationship("Machine", back_populates="workflow_steps")
    simulation_logs: Mapped[list["SimulationLog"]] = relationship(
        "SimulationLog",
        back_populates="workflow_step",
    )
