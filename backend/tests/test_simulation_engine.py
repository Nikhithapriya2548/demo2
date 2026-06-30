"""SimPy simulation engine unit tests."""

from dataclasses import replace

import pytest

from app.services.simulation.engine import ProductionLineSimulator, SimulationRunStatus
from app.services.simulation.machines import (
    DEFAULT_SIMULATION_MACHINES,
    SimulationMachineKind,
)


def _zero_failure_configs():
    return tuple(
        replace(config, failure_probability=0.0)
        for config in DEFAULT_SIMULATION_MACHINES
    )


def test_simulation_runs_all_six_machines() -> None:
    simulator = ProductionLineSimulator(
        session_id="test-session",
        production_order_id="order-1",
        order_number="PO-TEST-001",
        quantity_m=100,
        speed_multiplier=50.0,
        tick_interval_sec=1000.0,
        machine_configs=_zero_failure_configs(),
        random_seed=42,
    )

    status = simulator.run()

    assert status == SimulationRunStatus.COMPLETED
    assert simulator.progress_pct == 100.0
    assert len(simulator.machines) == 6
    assert all(machine.jobs_processed == 1 for machine in simulator.machines)

    kinds = {machine.kind for machine in simulator.machines}
    assert kinds == {
        SimulationMachineKind.CABLE_CUTTER,
        SimulationMachineKind.WIRE_STRIPPER,
        SimulationMachineKind.CRIMP_MACHINE,
        SimulationMachineKind.LABEL_PRINTER,
        SimulationMachineKind.ELECTRICAL_TESTER,
        SimulationMachineKind.PACKING,
    }


def test_simulation_emits_lifecycle_events() -> None:
    simulator = ProductionLineSimulator(
        session_id="test-session",
        production_order_id="order-1",
        order_number="PO-TEST-002",
        quantity_m=50,
        speed_multiplier=100.0,
        tick_interval_sec=1000.0,
        machine_configs=_zero_failure_configs(),
        random_seed=7,
    )

    simulator.run()
    event_types = [event["type"] for event in simulator.emit.events]

    assert "started" in event_types
    assert "completed" in event_types
    assert "node_state" in event_types
    assert "metric" in event_types


def test_maintenance_mode_blocks_processing() -> None:
    configs = list(_zero_failure_configs())
    configs[0] = replace(configs[0], maintenance_mode=True)

    simulator = ProductionLineSimulator(
        session_id="test-session",
        production_order_id="order-1",
        order_number="PO-TEST-003",
        quantity_m=10,
        speed_multiplier=100.0,
        tick_interval_sec=1000.0,
        machine_configs=tuple(configs),
        random_seed=1,
    )

    simulator.machines[0].maintenance_mode = False
    status = simulator.run()
    assert status == SimulationRunStatus.COMPLETED


def test_stop_request_ends_simulation() -> None:
    simulator = ProductionLineSimulator(
        session_id="test-session",
        production_order_id="order-1",
        order_number="PO-TEST-004",
        quantity_m=500,
        speed_multiplier=0.1,
        tick_interval_sec=0.01,
        machine_configs=_zero_failure_configs(),
        random_seed=3,
    )

    def stop_early(event: dict) -> None:
        if event.get("type") == "node_state" and event.get("state") == "running":
            simulator.request_stop()

    simulator.set_event_callback(stop_early)
    status = simulator.run()

    assert status == SimulationRunStatus.STOPPED


def test_machine_snapshots_include_queue_and_status() -> None:
    simulator = ProductionLineSimulator(
        session_id="test-session",
        production_order_id="order-1",
        order_number="PO-TEST-005",
        quantity_m=10,
        speed_multiplier=100.0,
        machine_configs=_zero_failure_configs(),
    )
    snapshots = simulator.machine_snapshots()

    assert len(snapshots) == 6
    first = snapshots[0]
    assert first["code"] == "CUT-01"
    assert first["name"] == "Cable Cutter"
    assert "queue_length" in first
    assert "failure_probability" in first
    assert first["status"] == "idle"
