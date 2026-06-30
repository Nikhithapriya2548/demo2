"""Cable type request/response schemas."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class CableTypeBase(BaseModel):
    code: str = Field(min_length=1, max_length=32, examples=["PWR-0.6-1KV"])
    name: str = Field(min_length=1, max_length=128, examples=["0.6/1 kV Power Cable"])
    description: str | None = Field(default=None, max_length=2000)
    conductor_count: int = Field(ge=1, examples=[3])
    diameter_mm: Decimal = Field(gt=0, max_digits=8, decimal_places=3, examples=["25.400"])
    insulation_type: str = Field(min_length=1, max_length=64, examples=["XLPE"])
    voltage_rating_kv: Decimal = Field(ge=0, max_digits=6, decimal_places=2, examples=["1.00"])
    max_length_m: int = Field(default=5000, ge=1, examples=[5000])


class CableTypeCreate(CableTypeBase):
    pass


class CableTypeUpdate(BaseModel):
    code: str | None = Field(default=None, min_length=1, max_length=32)
    name: str | None = Field(default=None, min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=2000)
    conductor_count: int | None = Field(default=None, ge=1)
    diameter_mm: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=3)
    insulation_type: str | None = Field(default=None, min_length=1, max_length=64)
    voltage_rating_kv: Decimal | None = Field(default=None, ge=0, max_digits=6, decimal_places=2)
    max_length_m: int | None = Field(default=None, ge=1)


class CableTypeResponse(ORMModel):
    id: uuid.UUID
    code: str
    name: str
    description: str | None
    conductor_count: int
    diameter_mm: Decimal
    insulation_type: str
    voltage_rating_kv: Decimal
    max_length_m: int
    created_at: datetime
    updated_at: datetime


class CableTypeBrief(ORMModel):
    id: uuid.UUID
    code: str
    name: str
