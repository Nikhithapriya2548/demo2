"""Report request/response schemas."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import ReportType
from app.schemas.common import ORMModel
from app.schemas.production_order import UserBrief


class ReportBase(BaseModel):
    production_order_id: uuid.UUID
    report_type: ReportType = Field(examples=[ReportType.PRODUCTION_SUMMARY])
    title: str = Field(min_length=1, max_length=256, examples=["Production Summary — PO-2026-001"])
    summary: str | None = Field(default=None, max_length=5000)
    content: dict[str, Any] = Field(default_factory=dict, examples=[{"efficiency_pct": 92.5}])


class ReportCreate(ReportBase):
    pass


class ReportUpdate(BaseModel):
    report_type: ReportType | None = None
    title: str | None = Field(default=None, min_length=1, max_length=256)
    summary: str | None = Field(default=None, max_length=5000)
    content: dict[str, Any] | None = None


class ReportResponse(ORMModel):
    id: uuid.UUID
    production_order_id: uuid.UUID
    generated_by_user_id: uuid.UUID
    report_type: ReportType
    title: str
    summary: str | None
    content: dict[str, Any]
    generated_at: datetime
    generated_by: UserBrief | None = None
