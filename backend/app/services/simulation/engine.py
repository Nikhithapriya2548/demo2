"""SimPy production line simulator."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any

import simpy

from app.services.simulation.events import EventEmitter
from app.services.simulation.machines import (
    DEFAULT_SIMULATION_MACHINES,
    SimMachine,
    SimulationMachineConfig,
    SimulationMachineKind,
    build_machines,
)


class SimulationRunStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    STOPPED = "stopped"


@dataclass
class ProductionLineSimulator:
    """Runs a production order through the assembly-line machines."""

    session_id: str
    production_order_id: str
    order_number: str
    quantity_m: int
    speed_multiplier: float = 1.0
    tick_interval_sec: float = 5.0
    machine_configs: tuple[SimulationMachineConfig, ...] = DEFAULT_SIMULATION_MACHINES
    random_seed: int | None = None

    env: simpy.Environment = field(init=False)
    emit: EventEmitter = field(init=False)
    machines: list[SimMachine] = field(init=False, default_factory=list)
    status: SimulationRunStatus = field(default=SimulationRunStatus.PENDING)
    progress_pct: float = field(default=0.0)
    sim_time: float = field(default=0.0)
    error_message: str | None = field(default=None)
    _stop_requested: bool = field(default=False, init=False)
    _completed_steps: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        self.env = simpy.Environment()
        self.emit = EventEmitter(
            session_id=self.session_id,
            production_order_id=self.production_order_id,
            order_number=self.order_number,
        )
        self.machines = build_machines(
            self.env,
            self.emit,
            configs=self.machine_configs,
            speed_multiplier=self.speed_multiplier,
            seed=self.random_seed,
        )

    @property
    def machine_count(self) -> int:
        return len(self.machines)

    def set_event_callback(self, callback) -> None:
        self.emit.on_event = callback

    def request_stop(self) -> None:
        self._stop_requested = True

    def set_maintenance(self, machine_kind: SimulationMachineKind, enabled: bool) -> bool:
        for machine in self.machines:
            if machine.kind == machine_kind:
                machine.maintenance_mode = enabled
                return True
        return False

    def machine_snapshots(self) -> list[dict[str, Any]]:
        snapshots = []
        for machine in self.machines:
            snapshot = machine.snapshot()
            snapshot["sim_time"] = self.sim_time
            snapshots.append(snapshot)
        return snapshots

    def run(self) -> SimulationRunStatus:
        self.status = SimulationRunStatus.RUNNING
        self.emit.started(self.quantity_m, self.machine_count)

        try:
            self.env.process(self._simulate_order())
            self._run_env()
        except simpy.Interrupt as exc:
            self.status = SimulationRunStatus.FAILED
            self.error_message = str(exc)
            self.emit.error(self.error_message, payload={"sim_time": self.sim_time})
        except RuntimeError as exc:
            if self._stop_requested:
                self.status = SimulationRunStatus.STOPPED
                self.emit.stopped(self.sim_time)
            else:
                self.status = SimulationRunStatus.FAILED
                self.error_message = str(exc)
                self.emit.error(self.error_message, payload={"sim_time": self.sim_time})
        else:
            if self._stop_requested:
                self.status = SimulationRunStatus.STOPPED
                self.emit.stopped(self.sim_time)
            elif self.status != SimulationRunStatus.FAILED:
                self.status = SimulationRunStatus.COMPLETED
                self.progress_pct = 100.0
                self.emit.completed(
                    self.sim_time,
                    summary={
                        "quantity_m": self.quantity_m,
                        "machines_used": self.machine_count,
                        "total_failures": sum(m.failure_count for m in self.machines),
                        "duration_sim_sec": self.sim_time,
                    },
                )

        return self.status

    def _run_env(self) -> None:
        last_tick = 0.0
        while self.env.peek() != float("inf"):
            if self._stop_requested:
                raise RuntimeError("Simulation stopped by user")

            next_event_time = self.env.peek()
            if next_event_time - last_tick >= self.tick_interval_sec:
                self.sim_time = self.env.now
                self.emit.tick(self.sim_time, self.progress_pct)
                for machine in self.machines:
                    snapshot = machine.snapshot()
                    snapshot["sim_time"] = self.sim_time
                    self.emit.node_state(snapshot)
                last_tick = self.env.now

            step_until = min(next_event_time, self.env.now + self.tick_interval_sec)
            if step_until <= self.env.now:
                self.env.step()
            else:
                self.env.run(until=step_until)

            self.sim_time = self.env.now

        self.env.run()

    def _simulate_order(self) -> simpy.events.Event:
        total_steps = len(self.machines)

        for index, machine in enumerate(self.machines):
            if self._stop_requested:
                raise RuntimeError("Simulation stopped by user")

            self.emit.node_state({**machine.snapshot(), "sim_time": self.env.now})
            try:
                yield machine.process_order(self.production_order_id, self.quantity_m)
            except simpy.Interrupt as exc:
                self.status = SimulationRunStatus.FAILED
                self.error_message = str(exc)
                self.emit.error(
                    f"Order failed at {machine.config.name}",
                    payload={
                        "machine_kind": machine.kind.value,
                        "code": machine.code,
                        "sim_time": self.env.now,
                        "detail": str(exc),
                    },
                )
                raise

            self._completed_steps = index + 1
            self.progress_pct = (self._completed_steps / total_steps) * 100.0
            self.emit.metric(
                name="order_progress_pct",
                value=self.progress_pct,
                payload={
                    "completed_steps": self._completed_steps,
                    "total_steps": total_steps,
                    "machine_code": machine.code,
                },
            )

        self.progress_pct = 100.0
