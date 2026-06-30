"""User ORM model."""

import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.base import TimestampMixin
from app.models.enums import UserRole


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(128), nullable=False)
    role: Mapped[UserRole] = mapped_column(default=UserRole.OPERATOR, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    production_orders: Mapped[list["ProductionOrder"]] = relationship(
        "ProductionOrder",
        back_populates="created_by",
        foreign_keys="ProductionOrder.created_by_user_id",
    )
    reports: Mapped[list["Report"]] = relationship(
        "Report",
        back_populates="generated_by",
        foreign_keys="Report.generated_by_user_id",
    )
    acknowledged_alarms: Mapped[list["Alarm"]] = relationship(
        "Alarm",
        back_populates="acknowledged_by",
        foreign_keys="Alarm.acknowledged_by_user_id",
    )
