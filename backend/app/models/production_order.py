"""ProductionOrder ORM model."""

import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.enums import OrderPriority, OrderStatus


class ProductionOrder(Base, TimestampMixin):
    __tablename__ = "production_orders"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_number: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    cable_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("cable_types.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    created_by_user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    quantity_m: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[OrderStatus] = mapped_column(default=OrderStatus.DRAFT, nullable=False, index=True)
    priority: Mapped[OrderPriority] = mapped_column(default=OrderPriority.NORMAL, nullable=False)
    requested_delivery_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    cable_type: Mapped["CableType"] = relationship("CableType", back_populates="production_orders")
    created_by: Mapped["User"] = relationship(
        "User",
        back_populates="production_orders",
        foreign_keys=[created_by_user_id],
    )
    workflow_steps: Mapped[list["WorkflowStep"]] = relationship(
        "WorkflowStep",
        back_populates="production_order",
        order_by="WorkflowStep.sequence_order",
        cascade="all, delete-orphan",
    )
    workflow_execution: Mapped["WorkflowExecution | None"] = relationship(
        "WorkflowExecution",
        back_populates="production_order",
        uselist=False,
        cascade="all, delete-orphan",
    )
    machine_logs: Mapped[list["MachineLog"]] = relationship(
        "MachineLog",
        back_populates="production_order",
    )
    simulation_logs: Mapped[list["SimulationLog"]] = relationship(
        "SimulationLog",
        back_populates="production_order",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list["Report"]] = relationship(
        "Report",
        back_populates="production_order",
        cascade="all, delete-orphan",
    )
    alarms: Mapped[list["Alarm"]] = relationship(
        "Alarm",
        back_populates="production_order",
    )
