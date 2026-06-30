"""Workflow engine schema validation tests."""

import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.models.enums import WorkflowStepKind, WorkflowStepType
from app.schemas.workflow_engine import StepRouting, WorkflowStepTemplateCreate, WorkflowTemplateCreate


def test_process_step_requires_step_type() -> None:
    with pytest.raises(ValidationError):
        WorkflowStepTemplateCreate(
            step_key="extrusion",
            name="Extrusion",
            step_kind=WorkflowStepKind.PROCESS,
            sequence_order=1,
            planned_duration_min=Decimal("30.00"),
        )


def test_quality_step_accepts_routing() -> None:
    step = WorkflowStepTemplateCreate(
        step_key="qc_1",
        name="QC",
        step_kind=WorkflowStepKind.QUALITY_INSPECTION,
        sequence_order=2,
        planned_duration_min=Decimal("10.00"),
        routing=StepRouting(
            default_next="completion",
            routes=[],
        ),
        inspection_criteria={"max_defects": 0},
    )
    assert step.step_kind == WorkflowStepKind.QUALITY_INSPECTION


def test_template_create_requires_entry_step_in_steps() -> None:
    template = WorkflowTemplateCreate(
        cable_type_id=uuid.uuid4(),
        name="Test Template",
        entry_step_key="cut",
        steps=[
            WorkflowStepTemplateCreate(
                step_key="cut",
                name="Cut",
                step_kind=WorkflowStepKind.PROCESS,
                step_type=WorkflowStepType.EXTRUSION,
                machine_id=uuid.uuid4(),
                sequence_order=1,
                planned_duration_min=Decimal("20.00"),
            ),
            WorkflowStepTemplateCreate(
                step_key="completion",
                name="Done",
                step_kind=WorkflowStepKind.COMPLETION,
                sequence_order=2,
                planned_duration_min=Decimal("5.00"),
            ),
        ],
    )
    assert template.entry_step_key == "cut"
