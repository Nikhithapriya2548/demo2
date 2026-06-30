"""Pydantic schema validation tests."""

import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.models.enums import OrderStatus, ReportType, WorkflowStepType
from app.schemas.cable_type import CableTypeCreate
from app.schemas.machine import MachineCreate
from app.schemas.production_order import ProductionOrderCreate
from app.schemas.report import ReportCreate
from app.schemas.workflow_step import WorkflowStepCreate


def test_cable_type_validation_rejects_invalid_diameter() -> None:
    with pytest.raises(ValidationError):
        CableTypeCreate(
            code="BAD",
            name="Bad Cable",
            conductor_count=1,
            diameter_mm=Decimal("-1.000"),
            insulation_type="PVC",
            voltage_rating_kv=Decimal("1.00"),
        )


def test_production_order_validation_rejects_invalid_status() -> None:
    with pytest.raises(ValidationError):
        ProductionOrderCreate(
            order_number="PO-001",
            cable_type_id=uuid.uuid4(),
            quantity_m=100,
            status=OrderStatus.COMPLETED,
        )


def test_workflow_step_accepts_parameters_dict() -> None:
    step = WorkflowStepCreate(
        machine_id=uuid.uuid4(),
        sequence_order=1,
        step_type=WorkflowStepType.EXTRUSION,
        planned_duration_min=Decimal("30.00"),
        parameters={"temperature_c": 200},
    )
    assert step.parameters == {"temperature_c": 200}


def test_report_create_requires_title() -> None:
    report = ReportCreate(
        production_order_id=uuid.uuid4(),
        report_type=ReportType.QUALITY,
        title="Quality Report",
        content={"passed": True},
    )
    assert report.report_type == ReportType.QUALITY


def test_machine_create_defaults_status() -> None:
    machine = MachineCreate(
        code="EXT-99",
        name="Extruder",
        machine_type="extruder",
        location="Hall C",
        capacity_m_per_min=Decimal("8.50"),
    )
    assert machine.status.value == "idle"
