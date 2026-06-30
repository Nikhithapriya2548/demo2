"""Cable workflow step template ORM model."""

import uuid
from decimal import Decimal

from sqlalchemy import ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.enums import WorkflowStepKind, WorkflowStepType


class CableWorkflowStepTemplate(Base, TimestampMixin):
    """Single step definition within a cable workflow template."""

    __tablename__ = "cable_workflow_step_templates"
    __table_args__ = (
        UniqueConstraint("template_id", "step_key", name="uq_template_step_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    template_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cable_workflow_templates.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_key: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    step_kind: Mapped[WorkflowStepKind] = mapped_column(nullable=False, index=True)
    step_type: Mapped[WorkflowStepType | None] = mapped_column(nullable=True)
    machine_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("machines.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    sequence_order: Mapped[int] = mapped_column(Integer, nullable=False)
    planned_duration_min: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    parameters: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    routing: Mapped[dict] = mapped_column(JSONB, nullable=False, server_default="{}")
    rework_target_step_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    max_rework_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    inspection_criteria: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    template: Mapped["CableWorkflowTemplate"] = relationship(
        "CableWorkflowTemplate",
        back_populates="steps",
    )
    machine: Mapped["Machine | None"] = relationship("Machine")
    runtime_steps: Mapped[list["WorkflowStep"]] = relationship(
        "WorkflowStep",
        back_populates="definition",
    )
