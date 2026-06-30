"""Workflow step request/response schemas."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field

from app.models.enums import WorkflowStepKind, WorkflowStepOutcome, WorkflowStepStatus, WorkflowStepType
from app.schemas.common import ORMModel
from app.schemas.machine import MachineBrief


class WorkflowStepBase(BaseModel):
    machine_id: uuid.UUID | None = None
    sequence_order: int = Field(ge=1, examples=[1])
    step_type: WorkflowStepType | None = Field(default=None, examples=[WorkflowStepType.EXTRUSION])
    step_kind: WorkflowStepKind | None = None
    step_key: str | None = Field(default=None, max_length=64)
    status: WorkflowStepStatus = Field(default=WorkflowStepStatus.PENDING)
    planned_duration_min: Decimal = Field(gt=0, max_digits=8, decimal_places=2, examples=["45.00"])
    actual_duration_min: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    parameters: dict[str, Any] | None = Field(
        default=None,
        examples=[{"temperature_c": 195, "line_speed_mpm": 12}],
    )


class WorkflowStepCreate(WorkflowStepBase):
    machine_id: uuid.UUID


class WorkflowStepUpdate(BaseModel):
    machine_id: uuid.UUID | None = None
    sequence_order: int | None = Field(default=None, ge=1)
    step_type: WorkflowStepType | None = None
    step_kind: WorkflowStepKind | None = None
    status: WorkflowStepStatus | None = None
    planned_duration_min: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    actual_duration_min: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    parameters: dict[str, Any] | None = None
    inspection_result: dict[str, Any] | None = None


class WorkflowStepResponse(ORMModel):
    id: uuid.UUID
    production_order_id: uuid.UUID
    definition_id: uuid.UUID | None = None
    step_key: str | None = None
    step_kind: WorkflowStepKind | None = None
    machine_id: uuid.UUID | None
    sequence_order: int
    step_type: WorkflowStepType | None
    status: WorkflowStepStatus
    outcome: WorkflowStepOutcome | None = None
    planned_duration_min: Decimal
    actual_duration_min: Decimal | None
    parameters: dict[str, Any] | None
    inspection_result: dict[str, Any] | None = None
    rework_attempt: int = 0
    created_at: datetime
    updated_at: datetime
    machine: MachineBrief | None = None
