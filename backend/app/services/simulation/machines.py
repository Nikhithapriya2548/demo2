"""Simulation machine definitions and SimPy machine model."""

from __future__ import annotations

import enum
import random
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

import simpy

if TYPE_CHECKING:
    from app.services.simulation.events import EventEmitter


class SimulationMachineKind(str, enum.Enum):
    CABLE_CUTTER = "cable_cutter"
    WIRE_STRIPPER = "wire_stripper"
    CRIMP_MACHINE = "crimp_machine"
    LABEL_PRINTER = "label_printer"
    ELECTRICAL_TESTER = "electrical_tester"
    PACKING = "packing"


class LiveMachineStatus(str, enum.Enum):
    IDLE = "idle"
    QUEUED = "queued"
    RUNNING = "running"
    MAINTENANCE = "maintenance"
    FAULT = "fault"
    OFFLINE = "offline"


@dataclass(frozen=True)
class SimulationMachineConfig:
    kind: SimulationMachineKind
    code: str
    name: str
    processing_time_sec: float
    time_per_unit_sec: float
    queue_capacity: int
    failure_probability: float
    maintenance_mode: bool = False
    sequence_order: int = 0

    def total_processing_time(self, quantity: int, speed_multiplier: float = 1.0) -> float:
        raw = self.processing_time_sec + (self.time_per_unit_sec * quantity)
        return raw / max(speed_multiplier, 0.1)


DEFAULT_SIMULATION_MACHINES: tuple[SimulationMachineConfig, ...] = (
    SimulationMachineConfig(
        kind=SimulationMachineKind.CABLE_CUTTER,
        code="CUT-01",
        name="Cable Cutter",
        processing_time_sec=30.0,
        time_per_unit_sec=0.01,
        queue_capacity=10,
        failure_probability=0.02,
        sequence_order=1,
    ),
    SimulationMachineConfig(
        kind=SimulationMachineKind.WIRE_STRIPPER,
        code="STR-01",
        name="Wire Stripper",
        processing_time_sec=25.0,
        time_per_unit_sec=0.008,
        queue_capacity=10,
        failure_probability=0.03,
        sequence_order=2,
    ),
    SimulationMachineConfig(
        kind=SimulationMachineKind.CRIMP_MACHINE,
        code="CRM-01",
        name="Crimp Machine",
        processing_time_sec=45.0,
        time_per_unit_sec=0.015,
        queue_capacity=8,
        failure_probability=0.05,
        sequence_order=3,
    ),
    SimulationMachineConfig(
        kind=SimulationMachineKind.LABEL_PRINTER,
        code="LBL-01",
        name="Label Printer",
        processing_time_sec=15.0,
        time_per_unit_sec=0.005,
        queue_capacity=15,
        failure_probability=0.01,
        sequence_order=4,
    ),
    SimulationMachineConfig(
        kind=SimulationMachineKind.ELECTRICAL_TESTER,
        code="TST-01",
        name="Electrical Tester",
        processing_time_sec=60.0,
        time_per_unit_sec=0.02,
        queue_capacity=5,
        failure_probability=0.04,
        sequence_order=5,
    ),
    SimulationMachineConfig(
        kind=SimulationMachineKind.PACKING,
        code="PCK-01",
        name="Packing",
        processing_time_sec=20.0,
        time_per_unit_sec=0.006,
        queue_capacity=12,
        failure_probability=0.02,
        sequence_order=6,
    ),
)


@dataclass
class SimMachine:
    """SimPy-backed machine with queue, failures, and live status."""

    env: simpy.Environment
    config: SimulationMachineConfig
    emit: EventEmitter
    speed_multiplier: float = 1.0
    rng: random.Random = field(default_factory=random.Random)

    def __post_init__(self) -> None:
        self.resource = simpy.Resource(self.env, capacity=1)
        self.wait_queue: simpy.Store = simpy.Store(self.env, capacity=self.config.queue_capacity)
        self.status = LiveMachineStatus.IDLE
        self.current_order_id: str | None = None
        self.jobs_processed = 0
        self.failure_count = 0
        self._maintenance_mode = self.config.maintenance_mode
        self.env.process(self._worker())

    @property
    def kind(self) -> SimulationMachineKind:
        return self.config.kind

    @property
    def code(self) -> str:
        return self.config.code

    @property
    def queue_length(self) -> int:
        return len(self.wait_queue.items) + len(self.resource.queue)

    @property
    def maintenance_mode(self) -> bool:
        return self._maintenance_mode

    @maintenance_mode.setter
    def maintenance_mode(self, value: bool) -> None:
        self._maintenance_mode = value
        if value:
            self.status = LiveMachineStatus.MAINTENANCE
        elif self.status == LiveMachineStatus.MAINTENANCE:
            self.status = LiveMachineStatus.IDLE
        self.emit.node_state(self.snapshot())

    def snapshot(self) -> dict[str, Any]:
        return {
            "machine_kind": self.kind.value,
            "code": self.code,
            "name": self.config.name,
            "status": self.status.value,
            "maintenance_mode": self.maintenance_mode,
            "queue_length": self.queue_length,
            "queue_capacity": self.config.queue_capacity,
            "failure_probability": self.config.failure_probability,
            "processing_time_sec": self.config.processing_time_sec,
            "time_per_unit_sec": self.config.time_per_unit_sec,
            "current_order_id": self.current_order_id,
            "jobs_processed": self.jobs_processed,
            "failure_count": self.failure_count,
            "sequence_order": self.config.sequence_order,
        }

    def process_order(self, order_id: str, quantity: int) -> simpy.events.Event:
        return self.env.process(self._enqueue_job(order_id, quantity))

    def _enqueue_job(self, order_id: str, quantity: int) -> simpy.events.Event:
        if self.queue_length >= self.config.queue_capacity:
            raise simpy.Interrupt(f"Queue full on {self.code}")

        done = self.env.event()
        yield self.wait_queue.put(
            {
                "order_id": order_id,
                "quantity": quantity,
                "done": done,
            }
        )
        yield done

    def _worker(self) -> simpy.events.Event:
        while True:
            job = yield self.wait_queue.get()
            order_id = job["order_id"]
            quantity = job["quantity"]
            done = job["done"]

            with self.resource.request() as request:
                if len(self.resource.queue) > 0:
                    self.status = LiveMachineStatus.QUEUED
                    self.emit.node_state(self.snapshot())

                yield request

                self.current_order_id = order_id

                if self.maintenance_mode:
                    self.status = LiveMachineStatus.MAINTENANCE
                    self.emit.node_state(self.snapshot())
                    yield from self._wait_for_maintenance_clear()

                self.status = LiveMachineStatus.RUNNING
                self.emit.node_state(self.snapshot())

                processing_time = self.config.total_processing_time(quantity, self.speed_multiplier)
                try:
                    yield from self._process_with_failure(order_id, quantity, processing_time)
                except simpy.Interrupt:
                    if not done.triggered:
                        done.succeed()
                    raise

                self.jobs_processed += 1
                self.current_order_id = None
                self.status = (
                    LiveMachineStatus.IDLE
                    if not self.maintenance_mode
                    else LiveMachineStatus.MAINTENANCE
                )
                self.emit.node_state(self.snapshot())

            if not done.triggered:
                done.succeed()

    def _wait_for_maintenance_clear(self) -> simpy.events.Event:
        while self.maintenance_mode:
            yield self.env.timeout(1.0 / max(self.speed_multiplier, 0.1))

    def _process_with_failure(
        self,
        order_id: str,
        quantity: int,
        processing_time: float,
    ) -> simpy.events.Event:
        elapsed = 0.0
        chunk = max(processing_time / 10, 0.5 / max(self.speed_multiplier, 0.1))

        while elapsed < processing_time:
            remaining = processing_time - elapsed
            step = min(chunk, remaining)
            yield self.env.timeout(step)
            elapsed += step

            if self.rng.random() < self.config.failure_probability:
                self.failure_count += 1
                self.status = LiveMachineStatus.FAULT
                self.emit.error(
                    f"Failure on {self.config.name} while processing order {order_id}",
                    payload={
                        "machine_kind": self.kind.value,
                        "code": self.code,
                        "order_id": order_id,
                        "sim_time": self.env.now,
                    },
                )
                self.emit.node_state(self.snapshot())

                repair_time = (self.config.processing_time_sec * 0.25) / max(self.speed_multiplier, 0.1)
                yield self.env.timeout(repair_time)

                if self.rng.random() < 0.15:
                    raise simpy.Interrupt(f"Unrecoverable failure on {self.code}")

                self.status = LiveMachineStatus.RUNNING
                self.emit.node_state(self.snapshot())

        self.emit.metric(
            name="machine_throughput",
            value=quantity,
            payload={
                "machine_kind": self.kind.value,
                "code": self.code,
                "order_id": order_id,
                "processing_time_sec": processing_time,
            },
        )


def build_machines(
    env: simpy.Environment,
    emit: EventEmitter,
    *,
    configs: tuple[SimulationMachineConfig, ...] | None = None,
    speed_multiplier: float = 1.0,
    seed: int | None = None,
) -> list[SimMachine]:
    machine_configs = configs or DEFAULT_SIMULATION_MACHINES
    rng = random.Random(seed)
    return [
        SimMachine(
            env=env,
            config=config,
            emit=emit,
            speed_multiplier=speed_multiplier,
            rng=rng,
        )
        for config in sorted(machine_configs, key=lambda item: item.sequence_order)
    ]
