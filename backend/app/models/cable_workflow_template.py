"""Cable-type workflow template ORM models."""

import uuid

from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class CableWorkflowTemplate(Base, TimestampMixin):
    """Configurable workflow definition for a cable type."""

    __tablename__ = "cable_workflow_templates"
    __table_args__ = (
        UniqueConstraint("cable_type_id", "version", name="uq_cable_workflow_template_version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    cable_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cable_types.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(nullable=False, default=1)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    entry_step_key: Mapped[str] = mapped_column(String(64), nullable=False)

    cable_type: Mapped["CableType"] = relationship("CableType", back_populates="workflow_templates")
    steps: Mapped[list["CableWorkflowStepTemplate"]] = relationship(
        "CableWorkflowStepTemplate",
        back_populates="template",
        cascade="all, delete-orphan",
        order_by="CableWorkflowStepTemplate.sequence_order",
    )
    executions: Mapped[list["WorkflowExecution"]] = relationship(
        "WorkflowExecution",
        back_populates="template",
    )
