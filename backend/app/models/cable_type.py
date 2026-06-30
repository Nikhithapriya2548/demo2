"""CableType ORM model."""

import uuid
from decimal import Decimal

from sqlalchemy import Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin


class CableType(Base, TimestampMixin):
    __tablename__ = "cable_types"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    conductor_count: Mapped[int] = mapped_column(nullable=False)
    diameter_mm: Mapped[Decimal] = mapped_column(Numeric(8, 3), nullable=False)
    insulation_type: Mapped[str] = mapped_column(String(64), nullable=False)
    voltage_rating_kv: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    max_length_m: Mapped[int] = mapped_column(nullable=False, default=5000)

    production_orders: Mapped[list["ProductionOrder"]] = relationship(
        "ProductionOrder",
        back_populates="cable_type",
    )
    workflow_templates: Mapped[list["CableWorkflowTemplate"]] = relationship(
        "CableWorkflowTemplate",
        back_populates="cable_type",
    )
