"""Seed the database with sample cable automation data."""

from __future__ import annotations

import asyncio
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from passlib.context import CryptContext
from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models import (
    Alarm,
    AlarmSeverity,
    CableType,
    CableWorkflowStepTemplate,
    CableWorkflowTemplate,
    LogLevel,
    Machine,
    MachineLog,
    MachineStatus,
    MachineType,
    OrderPriority,
    OrderStatus,
    ProductionOrder,
    Report,
    ReportType,
    SimulationEventType,
    SimulationLog,
    User,
    UserRole,
    WorkflowStep,
    WorkflowStepKind,
    WorkflowStepStatus,
    WorkflowStepType,
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Fixed UUIDs for reproducible seed data
USER_ADMIN_ID = uuid.UUID("11111111-1111-4111-8111-111111111111")
USER_SUPERVISOR_ID = uuid.UUID("22222222-2222-4222-8222-222222222222")
USER_OPERATOR_ID = uuid.UUID("33333333-3333-4333-8333-333333333333")

CABLE_POWER_ID = uuid.UUID("a1000001-0001-4001-8001-000000000001")
CABLE_FIBER_ID = uuid.UUID("a1000001-0001-4001-8001-000000000002")
CABLE_COAX_ID = uuid.UUID("a1000001-0001-4001-8001-000000000003")
CABLE_CONTROL_ID = uuid.UUID("a1000001-0001-4001-8001-000000000004")
CABLE_MV_ID = uuid.UUID("a1000001-0001-4001-8001-000000000005")
CABLE_DATA_ID = uuid.UUID("a1000001-0001-4001-8001-000000000006")

MACHINE_EXTRUDER_1 = uuid.UUID("b2000001-0001-4001-8001-000000000001")
MACHINE_STRANDER_1 = uuid.UUID("b2000001-0001-4001-8001-000000000002")
MACHINE_ARMOR_1 = uuid.UUID("b2000001-0001-4001-8001-000000000003")
MACHINE_JACKET_1 = uuid.UUID("b2000001-0001-4001-8001-000000000004")
MACHINE_TESTER_1 = uuid.UUID("b2000001-0001-4001-8001-000000000005")
MACHINE_SPOOLER_1 = uuid.UUID("b2000001-0001-4001-8001-000000000006")
MACHINE_EXTRUDER_2 = uuid.UUID("b2000001-0001-4001-8001-000000000007")
MACHINE_CAPSTAN_1 = uuid.UUID("b2000001-0001-4001-8001-000000000008")

ORDER_PO001_ID = uuid.UUID("c3000001-0001-4001-8001-000000000001")
ORDER_PO002_ID = uuid.UUID("c3000001-0001-4001-8001-000000000002")
ORDER_PO003_ID = uuid.UUID("c3000001-0001-4001-8001-000000000003")
ORDER_PO004_ID = uuid.UUID("c3000001-0001-4001-8001-000000000004")
ORDER_PO005_ID = uuid.UUID("c3000001-0001-4001-8001-000000000005")

DEFAULT_PASSWORD = "CableSim123!"


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


async def seed_users(session) -> None:
    users = [
        User(
            id=USER_ADMIN_ID,
            email="admin@cablesim.local",
            username="admin",
            hashed_password=hash_password(DEFAULT_PASSWORD),
            full_name="System Administrator",
            role=UserRole.ADMIN,
        ),
        User(
            id=USER_SUPERVISOR_ID,
            email="supervisor@cablesim.local",
            username="jsmith",
            hashed_password=hash_password(DEFAULT_PASSWORD),
            full_name="Jane Smith",
            role=UserRole.SUPERVISOR,
        ),
        User(
            id=USER_OPERATOR_ID,
            email="operator@cablesim.local",
            username="mchen",
            hashed_password=hash_password(DEFAULT_PASSWORD),
            full_name="Michael Chen",
            role=UserRole.OPERATOR,
        ),
    ]
    session.add_all(users)


async def seed_cable_types(session) -> None:
    cable_types = [
        CableType(
            id=CABLE_POWER_ID,
            code="PWR-0.6-1KV",
            name="0.6/1 kV Power Cable",
            description="Low-voltage three-core power cable for industrial distribution.",
            conductor_count=3,
            diameter_mm=Decimal("25.400"),
            insulation_type="XLPE",
            voltage_rating_kv=Decimal("1.00"),
            max_length_m=3000,
        ),
        CableType(
            id=CABLE_FIBER_ID,
            code="FIB-SM-24C",
            name="24-Core Single-Mode Fiber",
            description="Armored single-mode optical fiber cable for backbone networks.",
            conductor_count=24,
            diameter_mm=Decimal("12.700"),
            insulation_type="PE",
            voltage_rating_kv=Decimal("0.00"),
            max_length_m=6000,
        ),
        CableType(
            id=CABLE_COAX_ID,
            code="COAX-RG11",
            name="RG-11 Coaxial Cable",
            description="High-performance coaxial cable for RF transmission.",
            conductor_count=1,
            diameter_mm=Decimal("10.300"),
            insulation_type="Foam PE",
            voltage_rating_kv=Decimal("0.50"),
            max_length_m=2000,
        ),
        CableType(
            id=CABLE_CONTROL_ID,
            code="CTRL-12P",
            name="12-Pair Control Cable",
            description="Shielded multi-pair control cable for automation panels.",
            conductor_count=24,
            diameter_mm=Decimal("18.500"),
            insulation_type="PVC",
            voltage_rating_kv=Decimal("0.60"),
            max_length_m=1500,
        ),
        CableType(
            id=CABLE_MV_ID,
            code="MV-11KV",
            name="11 kV Medium Voltage Cable",
            description="Medium voltage cable with copper conductor and XLPE insulation.",
            conductor_count=1,
            diameter_mm=Decimal("32.000"),
            insulation_type="XLPE",
            voltage_rating_kv=Decimal("11.00"),
            max_length_m=2500,
        ),
        CableType(
            id=CABLE_DATA_ID,
            code="CAT6A-UTP",
            name="Cat6A UTP Data Cable",
            description="Category 6A unshielded twisted pair for 10G Ethernet.",
            conductor_count=8,
            diameter_mm=Decimal("7.600"),
            insulation_type="PE",
            voltage_rating_kv=Decimal("0.00"),
            max_length_m=500,
        ),
    ]
    session.add_all(cable_types)


async def seed_machines(session) -> None:
    machines = [
        Machine(
            id=MACHINE_EXTRUDER_1,
            code="EXT-01",
            name="Extruder Line 1",
            machine_type=MachineType.EXTRUDER,
            status=MachineStatus.RUNNING,
            location="Hall A - Bay 1",
            capacity_m_per_min=Decimal("12.50"),
            description="Primary XLPE extrusion line with dual-screw extruder.",
        ),
        Machine(
            id=MACHINE_STRANDER_1,
            code="STR-01",
            name="Planetary Strander 1",
            machine_type=MachineType.STRANDER,
            status=MachineStatus.RUNNING,
            location="Hall A - Bay 2",
            capacity_m_per_min=Decimal("18.00"),
            description="36-bobbin planetary stranding machine.",
        ),
        Machine(
            id=MACHINE_ARMOR_1,
            code="ARM-01",
            name="Steel Tape Armoring",
            machine_type=MachineType.ARMORING,
            status=MachineStatus.IDLE,
            location="Hall A - Bay 3",
            capacity_m_per_min=Decimal("15.00"),
        ),
        Machine(
            id=MACHINE_JACKET_1,
            code="JKT-01",
            name="Jacket Extruder 1",
            machine_type=MachineType.JACKETING,
            status=MachineStatus.RUNNING,
            location="Hall B - Bay 1",
            capacity_m_per_min=Decimal("20.00"),
        ),
        Machine(
            id=MACHINE_TESTER_1,
            code="TST-01",
            name="High Voltage Tester",
            machine_type=MachineType.TESTER,
            status=MachineStatus.IDLE,
            location="Hall B - QC Lab",
            capacity_m_per_min=Decimal("30.00"),
            description="Automated hipot and continuity test station.",
        ),
        Machine(
            id=MACHINE_SPOOLER_1,
            code="SPL-01",
            name="Automatic Spooler 1",
            machine_type=MachineType.SPOOLER,
            status=MachineStatus.IDLE,
            location="Hall B - Bay 4",
            capacity_m_per_min=Decimal("25.00"),
        ),
        Machine(
            id=MACHINE_EXTRUDER_2,
            code="EXT-02",
            name="Extruder Line 2",
            machine_type=MachineType.EXTRUDER,
            status=MachineStatus.MAINTENANCE,
            location="Hall A - Bay 4",
            capacity_m_per_min=Decimal("10.00"),
            description="Secondary extrusion line — scheduled maintenance.",
        ),
        Machine(
            id=MACHINE_CAPSTAN_1,
            code="CAP-01",
            name="Capstan Puller 1",
            machine_type=MachineType.CAPSTAN,
            status=MachineStatus.RUNNING,
            location="Hall A - Bay 5",
            capacity_m_per_min=Decimal("22.00"),
        ),
    ]
    session.add_all(machines)


def build_workflow_steps(
    order_id: uuid.UUID,
    step_defs: list[tuple[uuid.UUID, WorkflowStepType, MachineType, Decimal, WorkflowStepStatus, dict | None]],
) -> list[WorkflowStep]:
    machine_map = {
        MachineType.EXTRUDER: MACHINE_EXTRUDER_1,
        MachineType.STRANDER: MACHINE_STRANDER_1,
        MachineType.ARMORING: MACHINE_ARMOR_1,
        MachineType.JACKETING: MACHINE_JACKET_1,
        MachineType.TESTER: MACHINE_TESTER_1,
        MachineType.SPOOLER: MACHINE_SPOOLER_1,
    }
    steps = []
    for idx, (step_id, step_type, _machine_type, duration, status, params) in enumerate(step_defs, start=1):
        actual = duration if status == WorkflowStepStatus.COMPLETED else None
        steps.append(
            WorkflowStep(
                id=step_id,
                production_order_id=order_id,
                machine_id=machine_map[_machine_type],
                sequence_order=idx,
                step_type=step_type,
                status=status,
                planned_duration_min=duration,
                actual_duration_min=actual,
                parameters=params,
            )
        )
    return steps


async def seed_production_orders(session) -> None:
    now = datetime.now(timezone.utc)

    orders = [
        ProductionOrder(
            id=ORDER_PO001_ID,
            order_number="PO-2026-001",
            cable_type_id=CABLE_POWER_ID,
            created_by_user_id=USER_SUPERVISOR_ID,
            quantity_m=1500,
            status=OrderStatus.IN_PROGRESS,
            priority=OrderPriority.HIGH,
            requested_delivery_date=date(2026, 7, 15),
            started_at=now - timedelta(hours=6),
            notes="Rush order for substation upgrade project.",
        ),
        ProductionOrder(
            id=ORDER_PO002_ID,
            order_number="PO-2026-002",
            cable_type_id=CABLE_FIBER_ID,
            created_by_user_id=USER_SUPERVISOR_ID,
            quantity_m=3000,
            status=OrderStatus.SCHEDULED,
            priority=OrderPriority.NORMAL,
            requested_delivery_date=date(2026, 8, 1),
        ),
        ProductionOrder(
            id=ORDER_PO003_ID,
            order_number="PO-2026-003",
            cable_type_id=CABLE_MV_ID,
            created_by_user_id=USER_ADMIN_ID,
            quantity_m=800,
            status=OrderStatus.COMPLETED,
            priority=OrderPriority.URGENT,
            requested_delivery_date=date(2026, 6, 20),
            started_at=now - timedelta(days=5),
            completed_at=now - timedelta(days=2),
        ),
        ProductionOrder(
            id=ORDER_PO004_ID,
            order_number="PO-2026-004",
            cable_type_id=CABLE_CONTROL_ID,
            created_by_user_id=USER_OPERATOR_ID,
            quantity_m=600,
            status=OrderStatus.DRAFT,
            priority=OrderPriority.LOW,
            requested_delivery_date=date(2026, 9, 10),
        ),
        ProductionOrder(
            id=ORDER_PO005_ID,
            order_number="PO-2026-005",
            cable_type_id=CABLE_COAX_ID,
            created_by_user_id=USER_SUPERVISOR_ID,
            quantity_m=1200,
            status=OrderStatus.ON_HOLD,
            priority=OrderPriority.NORMAL,
            requested_delivery_date=date(2026, 7, 30),
            notes="On hold pending raw material delivery.",
        ),
    ]
    session.add_all(orders)

    steps = [
        *build_workflow_steps(ORDER_PO001_ID, [
            (uuid.UUID("d4000001-0001-4001-8001-000000000001"), WorkflowStepType.EXTRUSION, MachineType.EXTRUDER, Decimal("45.0"), WorkflowStepStatus.COMPLETED, {"temperature_c": 195, "line_speed_mpm": 12}),
            (uuid.UUID("d4000001-0001-4001-8001-000000000002"), WorkflowStepType.STRANDING, MachineType.STRANDER, Decimal("30.0"), WorkflowStepStatus.IN_PROGRESS, {"bobbin_count": 36}),
            (uuid.UUID("d4000001-0001-4001-8001-000000000003"), WorkflowStepType.JACKETING, MachineType.JACKETING, Decimal("25.0"), WorkflowStepStatus.PENDING, {"material": "PVC"}),
            (uuid.UUID("d4000001-0001-4001-8001-000000000004"), WorkflowStepType.TESTING, MachineType.TESTER, Decimal("15.0"), WorkflowStepStatus.PENDING, {"test_voltage_kv": 3.5}),
            (uuid.UUID("d4000001-0001-4001-8001-000000000005"), WorkflowStepType.SPOOLING, MachineType.SPOOLER, Decimal("20.0"), WorkflowStepStatus.PENDING, {"spool_length_m": 500}),
        ]),
        *build_workflow_steps(ORDER_PO002_ID, [
            (uuid.UUID("d4000001-0001-4001-8001-000000000006"), WorkflowStepType.STRANDING, MachineType.STRANDER, Decimal("60.0"), WorkflowStepStatus.PENDING, {"fiber_count": 24}),
            (uuid.UUID("d4000001-0001-4001-8001-000000000007"), WorkflowStepType.ARMORING, MachineType.ARMORING, Decimal("40.0"), WorkflowStepStatus.PENDING, {"armor_type": "steel_tape"}),
            (uuid.UUID("d4000001-0001-4001-8001-000000000008"), WorkflowStepType.JACKETING, MachineType.JACKETING, Decimal("35.0"), WorkflowStepStatus.PENDING, None),
            (uuid.UUID("d4000001-0001-4001-8001-000000000009"), WorkflowStepType.TESTING, MachineType.TESTER, Decimal("20.0"), WorkflowStepStatus.PENDING, {"otdr_test": True}),
            (uuid.UUID("d4000001-0001-4001-8001-00000000000a"), WorkflowStepType.SPOOLING, MachineType.SPOOLER, Decimal("30.0"), WorkflowStepStatus.PENDING, None),
        ]),
        *build_workflow_steps(ORDER_PO003_ID, [
            (uuid.UUID("d4000001-0001-4001-8001-00000000000b"), WorkflowStepType.EXTRUSION, MachineType.EXTRUDER, Decimal("55.0"), WorkflowStepStatus.COMPLETED, {"temperature_c": 210}),
            (uuid.UUID("d4000001-0001-4001-8001-00000000000c"), WorkflowStepType.ARMORING, MachineType.ARMORING, Decimal("35.0"), WorkflowStepStatus.COMPLETED, None),
            (uuid.UUID("d4000001-0001-4001-8001-00000000000d"), WorkflowStepType.JACKETING, MachineType.JACKETING, Decimal("30.0"), WorkflowStepStatus.COMPLETED, None),
            (uuid.UUID("d4000001-0001-4001-8001-00000000000e"), WorkflowStepType.TESTING, MachineType.TESTER, Decimal("25.0"), WorkflowStepStatus.COMPLETED, {"test_voltage_kv": 28}),
            (uuid.UUID("d4000001-0001-4001-8001-00000000000f"), WorkflowStepType.SPOOLING, MachineType.SPOOLER, Decimal("18.0"), WorkflowStepStatus.COMPLETED, None),
        ]),
    ]
    session.add_all(steps)


async def seed_machine_logs(session) -> None:
    now = datetime.now(timezone.utc)
    logs = [
        MachineLog(
            id=uuid.UUID("e5000001-0001-4001-8001-000000000001"),
            machine_id=MACHINE_EXTRUDER_1,
            production_order_id=ORDER_PO001_ID,
            level=LogLevel.INFO,
            message="Extrusion started for PO-2026-001",
            metrics={"line_speed_mpm": 12.5, "temperature_c": 195},
            logged_at=now - timedelta(hours=6),
        ),
        MachineLog(
            id=uuid.UUID("e5000001-0001-4001-8001-000000000002"),
            machine_id=MACHINE_EXTRUDER_1,
            production_order_id=ORDER_PO001_ID,
            level=LogLevel.INFO,
            message="Extrusion step completed successfully",
            metrics={"output_m": 1500, "scrap_pct": 0.8},
            logged_at=now - timedelta(hours=5),
        ),
        MachineLog(
            id=uuid.UUID("e5000001-0001-4001-8001-000000000003"),
            machine_id=MACHINE_STRANDER_1,
            production_order_id=ORDER_PO001_ID,
            level=LogLevel.INFO,
            message="Stranding in progress — 62% complete",
            metrics={"progress_pct": 62, "tension_n": 450},
            logged_at=now - timedelta(hours=1),
        ),
        MachineLog(
            id=uuid.UUID("e5000001-0001-4001-8001-000000000004"),
            machine_id=MACHINE_EXTRUDER_2,
            level=LogLevel.WARNING,
            message="Scheduled maintenance — line offline",
            metrics={"maintenance_hours_remaining": 4},
            logged_at=now - timedelta(hours=2),
        ),
        MachineLog(
            id=uuid.UUID("e5000001-0001-4001-8001-000000000005"),
            machine_id=MACHINE_TESTER_1,
            production_order_id=ORDER_PO003_ID,
            level=LogLevel.INFO,
            message="Hipot test passed for PO-2026-003",
            metrics={"test_voltage_kv": 28, "leakage_ma": 0.3},
            logged_at=now - timedelta(days=2, hours=3),
        ),
        MachineLog(
            id=uuid.UUID("e5000001-0001-4001-8001-000000000006"),
            machine_id=MACHINE_CAPSTAN_1,
            production_order_id=ORDER_PO001_ID,
            level=LogLevel.DEBUG,
            message="Capstan tension adjusted",
            metrics={"tension_n": 520, "speed_mpm": 18},
            logged_at=now - timedelta(minutes=30),
        ),
    ]
    session.add_all(logs)


async def seed_simulation_logs(session) -> None:
    step_extrusion = uuid.UUID("d4000001-0001-4001-8001-000000000001")
    step_stranding = uuid.UUID("d4000001-0001-4001-8001-000000000002")

    logs = [
        SimulationLog(
            id=uuid.UUID("f6000001-0001-4001-8001-000000000001"),
            production_order_id=ORDER_PO001_ID,
            event_type=SimulationEventType.STARTED,
            sim_time=Decimal("0.0000"),
            message="Simulation started for PO-2026-001",
            payload={"workflow_steps": 5, "quantity_m": 1500},
        ),
        SimulationLog(
            id=uuid.UUID("f6000001-0001-4001-8001-000000000002"),
            production_order_id=ORDER_PO001_ID,
            workflow_step_id=step_extrusion,
            event_type=SimulationEventType.NODE_STATE,
            sim_time=Decimal("0.0000"),
            message="Extrusion step started",
            payload={"node_id": "extruder-1", "state": "running"},
        ),
        SimulationLog(
            id=uuid.UUID("f6000001-0001-4001-8001-000000000003"),
            production_order_id=ORDER_PO001_ID,
            workflow_step_id=step_extrusion,
            event_type=SimulationEventType.METRIC,
            sim_time=Decimal("2700.0000"),
            payload={"name": "throughput_m_per_min", "value": 12.5},
        ),
        SimulationLog(
            id=uuid.UUID("f6000001-0001-4001-8001-000000000004"),
            production_order_id=ORDER_PO001_ID,
            workflow_step_id=step_extrusion,
            event_type=SimulationEventType.NODE_STATE,
            sim_time=Decimal("2700.0000"),
            message="Extrusion step completed",
            payload={"node_id": "extruder-1", "state": "completed", "progress": 1.0},
        ),
        SimulationLog(
            id=uuid.UUID("f6000001-0001-4001-8001-000000000005"),
            production_order_id=ORDER_PO001_ID,
            workflow_step_id=step_stranding,
            event_type=SimulationEventType.TICK,
            sim_time=Decimal("3600.0000"),
            payload={"sim_time": 3600, "active_step": "stranding"},
        ),
        SimulationLog(
            id=uuid.UUID("f6000001-0001-4001-8001-000000000006"),
            production_order_id=ORDER_PO003_ID,
            event_type=SimulationEventType.COMPLETED,
            sim_time=Decimal("9900.0000"),
            message="Simulation completed for PO-2026-003",
            payload={"duration_s": 9900, "units_produced": 800, "efficiency_pct": 94.2},
        ),
    ]
    session.add_all(logs)


async def seed_reports(session) -> None:
    reports = [
        Report(
            id=uuid.UUID("07000001-0001-4001-8001-000000000001"),
            production_order_id=ORDER_PO003_ID,
            generated_by_user_id=USER_SUPERVISOR_ID,
            report_type=ReportType.PRODUCTION_SUMMARY,
            title="Production Summary — PO-2026-003",
            summary="800m of 11 kV MV cable produced with 94.2% efficiency.",
            content={
                "order_number": "PO-2026-003",
                "quantity_requested_m": 800,
                "quantity_produced_m": 800,
                "scrap_m": 12,
                "efficiency_pct": 94.2,
                "total_duration_hours": 2.75,
            },
        ),
        Report(
            id=uuid.UUID("07000001-0001-4001-8001-000000000002"),
            production_order_id=ORDER_PO003_ID,
            generated_by_user_id=USER_SUPERVISOR_ID,
            report_type=ReportType.QUALITY,
            title="Quality Report — PO-2026-003",
            summary="All quality checks passed. Hipot test at 28 kV within tolerance.",
            content={
                "tests_passed": 5,
                "tests_failed": 0,
                "hipot_kv": 28,
                "continuity_ohm": 0.02,
                "insulation_mohm": 1500,
            },
        ),
        Report(
            id=uuid.UUID("07000001-0001-4001-8001-000000000003"),
            production_order_id=ORDER_PO001_ID,
            generated_by_user_id=USER_OPERATOR_ID,
            report_type=ReportType.SIMULATION,
            title="Simulation Progress — PO-2026-001",
            summary="Simulation 40% complete. Stranding step in progress.",
            content={
                "sim_progress_pct": 40,
                "current_step": "stranding",
                "estimated_completion_min": 85,
            },
        ),
        Report(
            id=uuid.UUID("07000001-0001-4001-8001-000000000004"),
            production_order_id=ORDER_PO001_ID,
            generated_by_user_id=USER_ADMIN_ID,
            report_type=ReportType.EFFICIENCY,
            title="Line Efficiency — Hall A",
            summary="Hall A running at 87% capacity utilization.",
            content={
                "hall": "A",
                "utilization_pct": 87,
                "machines_running": 4,
                "machines_total": 6,
            },
        ),
    ]
    session.add_all(reports)


async def seed_alarms(session) -> None:
    now = datetime.now(timezone.utc)
    alarms = [
        Alarm(
            id=uuid.UUID("08000001-0001-4001-8001-000000000001"),
            machine_id=MACHINE_EXTRUDER_2,
            severity=AlarmSeverity.INFO,
            code="MAINT-001",
            message="Scheduled maintenance in progress on EXT-02",
            is_acknowledged=True,
            acknowledged_by_user_id=USER_OPERATOR_ID,
            acknowledged_at=now - timedelta(hours=3),
            triggered_at=now - timedelta(hours=4),
        ),
        Alarm(
            id=uuid.UUID("08000001-0001-4001-8001-000000000002"),
            machine_id=MACHINE_STRANDER_1,
            production_order_id=ORDER_PO001_ID,
            severity=AlarmSeverity.WARNING,
            code="TENS-042",
            message="Strander tension approaching upper limit (450N / 500N max)",
            is_acknowledged=False,
            triggered_at=now - timedelta(minutes=45),
        ),
        Alarm(
            id=uuid.UUID("08000001-0001-4001-8001-000000000003"),
            machine_id=MACHINE_EXTRUDER_1,
            production_order_id=ORDER_PO001_ID,
            severity=AlarmSeverity.CRITICAL,
            code="TEMP-015",
            message="Barrel zone 2 temperature exceeded setpoint by 8°C",
            is_acknowledged=True,
            acknowledged_by_user_id=USER_SUPERVISOR_ID,
            acknowledged_at=now - timedelta(hours=5, minutes=30),
            resolved_at=now - timedelta(hours=5),
            triggered_at=now - timedelta(hours=5, minutes=45),
        ),
        Alarm(
            id=uuid.UUID("08000001-0001-4001-8001-000000000004"),
            machine_id=MACHINE_JACKET_1,
            severity=AlarmSeverity.INFO,
            code="MATL-003",
            message="PVC compound hopper at 25% — refill recommended",
            is_acknowledged=False,
            triggered_at=now - timedelta(minutes=15),
        ),
        Alarm(
            id=uuid.UUID("08000001-0001-4001-8001-000000000005"),
            machine_id=MACHINE_TESTER_1,
            production_order_id=ORDER_PO003_ID,
            severity=AlarmSeverity.EMERGENCY,
            code="SAFE-001",
            message="Emergency stop triggered during hipot test — investigation required",
            is_acknowledged=True,
            acknowledged_by_user_id=USER_ADMIN_ID,
            acknowledged_at=now - timedelta(days=2, hours=4),
            resolved_at=now - timedelta(days=2, hours=2),
            triggered_at=now - timedelta(days=2, hours=5),
        ),
    ]
    session.add_all(alarms)


async def seed_workflow_templates(session) -> None:
    power_template = CableWorkflowTemplate(
        id=uuid.UUID("w1000001-0001-4001-8001-000000000001"),
        cable_type_id=CABLE_POWER_ID,
        name="Power Cable Standard Line",
        description="Sequential process with QC gates, rework, scrap, and completion.",
        version=1,
        is_active=True,
        entry_step_key="extrusion",
    )
    session.add(power_template)

    power_steps = [
        CableWorkflowStepTemplate(
            id=uuid.UUID("w2000001-0001-4001-8001-000000000001"),
            template_id=power_template.id,
            step_key="extrusion",
            name="Extrusion",
            step_kind=WorkflowStepKind.PROCESS,
            step_type=WorkflowStepType.EXTRUSION,
            machine_id=MACHINE_EXTRUDER_1,
            sequence_order=1,
            planned_duration_min=Decimal("45.00"),
            parameters={"temperature_c": 195},
            routing={"default_next": "qc_extrusion"},
        ),
        CableWorkflowStepTemplate(
            id=uuid.UUID("w2000001-0001-4001-8001-000000000002"),
            template_id=power_template.id,
            step_key="qc_extrusion",
            name="Extrusion Quality Inspection",
            step_kind=WorkflowStepKind.QUALITY_INSPECTION,
            sequence_order=2,
            planned_duration_min=Decimal("10.00"),
            inspection_criteria={"diameter_tolerance_mm": 0.5, "surface_defects": False},
            rework_target_step_key="extrusion",
            max_rework_attempts=2,
            routing={
                "routes": [
                    {"condition": {"field": "quality_passed", "op": "eq", "value": True}, "next": "stranding"},
                    {"condition": {"field": "quality_passed", "op": "eq", "value": False}, "next": "extrusion"},
                ],
                "default_next": "scrap",
            },
        ),
        CableWorkflowStepTemplate(
            id=uuid.UUID("w2000001-0001-4001-8001-000000000003"),
            template_id=power_template.id,
            step_key="stranding",
            name="Stranding",
            step_kind=WorkflowStepKind.PROCESS,
            step_type=WorkflowStepType.STRANDING,
            machine_id=MACHINE_STRANDER_1,
            sequence_order=3,
            planned_duration_min=Decimal("30.00"),
            routing={"default_next": "testing"},
        ),
        CableWorkflowStepTemplate(
            id=uuid.UUID("w2000001-0001-4001-8001-000000000004"),
            template_id=power_template.id,
            step_key="testing",
            name="Electrical Testing",
            step_kind=WorkflowStepKind.QUALITY_INSPECTION,
            step_type=WorkflowStepType.TESTING,
            machine_id=MACHINE_TESTER_1,
            sequence_order=4,
            planned_duration_min=Decimal("15.00"),
            inspection_criteria={"test_voltage_kv": 3.5},
            rework_target_step_key="stranding",
            max_rework_attempts=1,
            routing={
                "routes": [
                    {"condition": {"field": "quality_passed", "op": "eq", "value": True}, "next": "completion"},
                    {"condition": {"field": "quality_passed", "op": "eq", "value": False}, "next": "scrap"},
                ],
            },
        ),
        CableWorkflowStepTemplate(
            id=uuid.UUID("w2000001-0001-4001-8001-000000000005"),
            template_id=power_template.id,
            step_key="scrap",
            name="Scrap Disposition",
            step_kind=WorkflowStepKind.SCRAP,
            sequence_order=5,
            planned_duration_min=Decimal("5.00"),
            routing={},
        ),
        CableWorkflowStepTemplate(
            id=uuid.UUID("w2000001-0001-4001-8001-000000000006"),
            template_id=power_template.id,
            step_key="completion",
            name="Order Completion",
            step_kind=WorkflowStepKind.COMPLETION,
            machine_id=MACHINE_SPOOLER_1,
            sequence_order=6,
            planned_duration_min=Decimal("10.00"),
            routing={},
        ),
    ]
    session.add_all(power_steps)

    fiber_template = CableWorkflowTemplate(
        id=uuid.UUID("w1000001-0001-4001-8001-000000000002"),
        cable_type_id=CABLE_FIBER_ID,
        name="Fiber Cable Assembly",
        description="Fiber workflow with conditional jacketing route.",
        version=1,
        is_active=True,
        entry_step_key="stranding",
    )
    session.add(fiber_template)
    session.add_all(
        [
            CableWorkflowStepTemplate(
                template_id=fiber_template.id,
                step_key="stranding",
                name="Fiber Stranding",
                step_kind=WorkflowStepKind.PROCESS,
                step_type=WorkflowStepType.STRANDING,
                machine_id=MACHINE_STRANDER_1,
                sequence_order=1,
                planned_duration_min=Decimal("60.00"),
                routing={"default_next": "jacketing"},
            ),
            CableWorkflowStepTemplate(
                template_id=fiber_template.id,
                step_key="jacketing",
                name="Jacketing",
                step_kind=WorkflowStepKind.CONDITIONAL,
                step_type=WorkflowStepType.JACKETING,
                machine_id=MACHINE_JACKET_1,
                sequence_order=2,
                planned_duration_min=Decimal("35.00"),
                routing={
                    "routes": [
                        {"condition": {"field": "requires_armoring", "op": "eq", "value": True}, "next": "armoring"},
                    ],
                    "default_next": "testing",
                },
            ),
            CableWorkflowStepTemplate(
                template_id=fiber_template.id,
                step_key="armoring",
                name="Armoring",
                step_kind=WorkflowStepKind.PROCESS,
                step_type=WorkflowStepType.ARMORING,
                machine_id=MACHINE_ARMOR_1,
                sequence_order=3,
                planned_duration_min=Decimal("40.00"),
                routing={"default_next": "testing"},
            ),
            CableWorkflowStepTemplate(
                template_id=fiber_template.id,
                step_key="testing",
                name="OTDR Testing",
                step_kind=WorkflowStepKind.QUALITY_INSPECTION,
                machine_id=MACHINE_TESTER_1,
                sequence_order=4,
                planned_duration_min=Decimal("20.00"),
                inspection_criteria={"otdr_loss_db": 0.3},
                routing={"default_next": "completion"},
            ),
            CableWorkflowStepTemplate(
                template_id=fiber_template.id,
                step_key="completion",
                name="Completion",
                step_kind=WorkflowStepKind.COMPLETION,
                machine_id=MACHINE_SPOOLER_1,
                sequence_order=5,
                planned_duration_min=Decimal("15.00"),
                routing={},
            ),
            CableWorkflowStepTemplate(
                template_id=fiber_template.id,
                step_key="scrap",
                name="Scrap",
                step_kind=WorkflowStepKind.SCRAP,
                sequence_order=6,
                planned_duration_min=Decimal("5.00"),
                routing={},
            ),
        ]
    )


async def run_seed(force: bool = False) -> None:
    async with AsyncSessionLocal() as session:
        existing = await session.scalar(select(User).limit(1))
        if existing and not force:
            print("Database already seeded. Use --force to re-seed.")
            return

        if force and existing:
            print("Force re-seed: clearing existing data is not implemented.")
            print("Drop and recreate the database, then run: alembic upgrade head && python -m app.db.seed")
            return

        await seed_users(session)
        await seed_cable_types(session)
        await seed_machines(session)
        await seed_workflow_templates(session)
        await seed_production_orders(session)
        await seed_machine_logs(session)
        await seed_simulation_logs(session)
        await seed_reports(session)
        await seed_alarms(session)

        await session.commit()
        print("Database seeded successfully.")
        print(f"  Default password for all users: {DEFAULT_PASSWORD}")
        print("  Users: admin, jsmith, mchen, alee")


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Seed the Cable Automation database.")
    parser.add_argument("--force", action="store_true", help="Re-seed even if data exists.")
    args = parser.parse_args()
    asyncio.run(run_seed(force=args.force))


if __name__ == "__main__":
    main()
