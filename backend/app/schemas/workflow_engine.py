"""Workflow engine API schemas."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field, model_validator

from app.models.enums import (
    WorkflowExecutionStatus,
    WorkflowStepKind,
    WorkflowStepOutcome,
    WorkflowStepStatus,
    WorkflowStepType,
)
from app.schemas.common import ORMModel
from app.schemas.machine import MachineBrief


class RoutingCondition(BaseModel):
    field: str = Field(examples=["quality_passed"])
    op: str = Field(default="eq", examples=["eq", "ne", "gt", "truthy"])
    value: Any = None


class RoutingRule(BaseModel):
    condition: RoutingCondition
    next: str = Field(description="Target step_key when condition matches")


class StepRouting(BaseModel):
    default_next: str | None = Field(default=None, description="Next step when no conditional route matches")
    routes: list[RoutingRule] = Field(default_factory=list)


class WorkflowStepTemplateBase(BaseModel):
    step_key: str = Field(min_length=1, max_length=64, pattern=r"^[a-z0-9_]+$")
    name: str = Field(min_length=1, max_length=128)
    step_kind: WorkflowStepKind
    step_type: WorkflowStepType | None = None
    machine_id: uuid.UUID | None = None
    sequence_order: int = Field(ge=1)
    planned_duration_min: Decimal = Field(gt=0, max_digits=8, decimal_places=2)
    parameters: dict[str, Any] | None = None
    routing: StepRouting = Field(default_factory=StepRouting)
    rework_target_step_key: str | None = None
    max_rework_attempts: int = Field(default=3, ge=0, le=20)
    inspection_criteria: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_process_step(self):
        if self.step_kind == WorkflowStepKind.PROCESS and self.step_type is None:
            raise ValueError("Process steps require step_type")
        return self


class WorkflowStepTemplateCreate(WorkflowStepTemplateBase):
    pass


class WorkflowStepTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    step_kind: WorkflowStepKind | None = None
    step_type: WorkflowStepType | None = None
    machine_id: uuid.UUID | None = None
    sequence_order: int | None = Field(default=None, ge=1)
    planned_duration_min: Decimal | None = Field(default=None, gt=0, max_digits=8, decimal_places=2)
    parameters: dict[str, Any] | None = None
    routing: StepRouting | None = None
    rework_target_step_key: str | None = None
    max_rework_attempts: int | None = Field(default=None, ge=0, le=20)
    inspection_criteria: dict[str, Any] | None = None


class WorkflowStepTemplateResponse(ORMModel):
    id: uuid.UUID
    template_id: uuid.UUID
    step_key: str
    name: str
    step_kind: WorkflowStepKind
    step_type: WorkflowStepType | None
    machine_id: uuid.UUID | None
    sequence_order: int
    planned_duration_min: Decimal
    parameters: dict[str, Any] | None
    routing: dict[str, Any]
    rework_target_step_key: str | None
    max_rework_attempts: int
    inspection_criteria: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime
    machine: MachineBrief | None = None


class WorkflowTemplateBase(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    description: str | None = None
    version: int = Field(default=1, ge=1)
    is_active: bool = True
    entry_step_key: str = Field(min_length=1, max_length=64)


class WorkflowTemplateCreate(WorkflowTemplateBase):
    cable_type_id: uuid.UUID
    steps: list[WorkflowStepTemplateCreate] = Field(min_length=1)


class WorkflowTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    description: str | None = None
    is_active: bool | None = None
    entry_step_key: str | None = Field(default=None, min_length=1, max_length=64)


class WorkflowTemplateResponse(ORMModel):
    id: uuid.UUID
    cable_type_id: uuid.UUID
    name: str
    description: str | None
    version: int
    is_active: bool
    entry_step_key: str
    created_at: datetime
    updated_at: datetime
    steps: list[WorkflowStepTemplateResponse] = Field(default_factory=list)


class WorkflowInstantiateRequest(BaseModel):
    production_order_id: uuid.UUID
    template_id: uuid.UUID | None = None
    replace_existing: bool = False


class WorkflowAdvanceRequest(BaseModel):
    step_key: str | None = None
    actual_duration_min: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)
    context_updates: dict[str, Any] | None = None


class WorkflowInspectionRequest(BaseModel):
    step_key: str | None = None
    passed: bool
    metrics: dict[str, Any] | None = None
    actual_duration_min: Decimal | None = Field(default=None, ge=0, max_digits=8, decimal_places=2)


class WorkflowReworkRequest(BaseModel):
    from_step_key: str
    target_step_key: str | None = None
    reason: str | None = None


class WorkflowScrapRequest(BaseModel):
    from_step_key: str
    reason: str | None = None


class WorkflowRuntimeStepResponse(ORMModel):
    id: uuid.UUID
    step_key: str | None
    step_kind: WorkflowStepKind | None
    sequence_order: int
    step_type: WorkflowStepType | None
    status: WorkflowStepStatus
    outcome: WorkflowStepOutcome | None
    planned_duration_min: Decimal
    actual_duration_min: Decimal | None
    inspection_result: dict[str, Any] | None
    rework_attempt: int
    machine: MachineBrief | None = None


class WorkflowExecutionResponse(ORMModel):
    id: uuid.UUID
    production_order_id: uuid.UUID
    template_id: uuid.UUID
    status: WorkflowExecutionStatus
    current_step_key: str | None
    context: dict[str, Any]
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime
    steps: list[WorkflowRuntimeStepResponse] = Field(default_factory=list)
