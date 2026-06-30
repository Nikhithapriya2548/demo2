"""Machine request/response schemas."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import MachineStatus, MachineType
from app.schemas.common import ORMModel


class MachineBase(BaseModel):
    code: str = Field(min_length=1, max_length=32, examples=["EXT-01"])
    name: str = Field(min_length=1, max_length=128, examples=["Extruder Line 1"])
    machine_type: MachineType = Field(examples=[MachineType.EXTRUDER])
    status: MachineStatus = Field(default=MachineStatus.IDLE, examples=[MachineStatus.IDLE])
    location: str = Field(min_length=1, max_length=64, examples=["Hall A - Bay 1"])
    capacity_m_per_min: Decimal = Field(gt=0, max_digits=8, decimal_places=2, examples=["12.50"])
    is_active: bool = Field(default=True)
    description: str | None = Field(default=None, max_length=2000)


class MachineCreate(MachineBase):
    pass


class MachineUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32)
    name: str | None = Field(default=None, min_length=1, max_length=128)
    machine_type: MachineType | None = None
    status: MachineStatus | None = None
    location: str | None = Field(default=None, min_length=1, max_length=64)
    capacity_m_per_min: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    is_active: bool | None = None
    description: str | None = Field(default=None, max_length=2000)


class MachineResponse(ORMModel):
    id: uuid.UUID
    code: str
    name: str
    machine_type: MachineType
    status: MachineStatus
    location: str
    capacity_m_per_min: Decimal
    is_active: bool
    description: str | None
    created_at: datetime
    updated_at: datetime


class MachineBrief(ORMModel):
    id: uuid.UUID
    code: str
    name: str
    machine_type: MachineType
