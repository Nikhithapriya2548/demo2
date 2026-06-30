"""Production order request/response schemas."""

import uuid
from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.models.enums import OrderPriority, OrderStatus
from app.schemas.cable_type import CableTypeBrief
from app.schemas.common import ORMModel


class UserBrief(ORMModel):
    id: uuid.UUID
    username: str
    full_name: str


class ProductionOrderBase(BaseModel):
    order_number: str = Field(min_length=1, max_length=32, examples=["PO-2026-001"])
    cable_type_id: uuid.UUID
    quantity_m: int = Field(gt=0, examples=[1500])
    priority: OrderPriority = Field(default=OrderPriority.NORMAL)
    requested_delivery_date: date | None = None
    notes: str | None = Field(default=None, max_length=5000)


class ProductionOrderCreate(ProductionOrderBase):
    status: OrderStatus = Field(default=OrderStatus.DRAFT)

    @field_validator("status")
    @classmethod
    def restrict_initial_status(cls, value: OrderStatus) -> OrderStatus:
        if value not in {OrderStatus.DRAFT, OrderStatus.SCHEDULED}:
            raise ValueError("New orders can only be created as draft or scheduled")
        return value


class ProductionOrderUpdate(BaseModel):
    order_number: str | None = Field(default=None, min_length=1, max_length=32)
    cable_type_id: uuid.UUID | None = None
    quantity_m: int | None = Field(default=None, gt=0)
    status: OrderStatus | None = None
    priority: OrderPriority | None = None
    requested_delivery_date: date | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    notes: str | None = Field(default=None, max_length=5000)


class ProductionOrderResponse(ORMModel):
    id: uuid.UUID
    order_number: str
    cable_type_id: uuid.UUID
    created_by_user_id: uuid.UUID
    quantity_m: int
    status: OrderStatus
    priority: OrderPriority
    requested_delivery_date: date | None
    started_at: datetime | None
    completed_at: datetime | None
    notes: str | None
    created_at: datetime
    updated_at: datetime
    cable_type: CableTypeBrief | None = None
    created_by: UserBrief | None = None
