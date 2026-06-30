"""Machine ORM model."""

import uuid
from decimal import Decimal

from sqlalchemy import Boolean, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.enums import MachineStatus, MachineType


class Machine(Base, TimestampMixin):
    __tablename__ = "machines"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    machine_type: Mapped[MachineType] = mapped_column(nullable=False, index=True)
    status: Mapped[MachineStatus] = mapped_column(default=MachineStatus.IDLE, nullable=False)
    location: Mapped[str] = mapped_column(String(64), nullable=False)
    capacity_m_per_min: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    workflow_steps: Mapped[list["WorkflowStep"]] = relationship(
        "WorkflowStep",
        back_populates="machine",
    )
    machine_logs: Mapped[list["MachineLog"]] = relationship(
        "MachineLog",
        back_populates="machine",
    )
    alarms: Mapped[list["Alarm"]] = relationship(
        "Alarm",
        back_populates="machine",
    )
