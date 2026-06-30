"""Simulation event emission helpers."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any, Callable

from app.models.enums import SimulationEventType


EventCallback = Callable[[dict[str, Any]], None]


@dataclass
class EventEmitter:
    session_id: str
    production_order_id: str
    order_number: str
    on_event: EventCallback | None = None
    _events: list[dict[str, Any]] = field(default_factory=list)

    def _emit(self, event_type: SimulationEventType, message: str | None = None, **payload: Any) -> None:
        event = {
            "type": event_type.value,
            "session_id": self.session_id,
            "production_order_id": self.production_order_id,
            "order_number": self.order_number,
            "timestamp": datetime.now(UTC).isoformat(),
            "message": message,
            **payload,
        }
        self._events.append(event)
        if self.on_event is not None:
            self.on_event(event)

    def started(self, quantity: int, machine_count: int) -> None:
        self._emit(
            SimulationEventType.STARTED,
            message=f"Simulation started for {self.order_number}",
            quantity_m=quantity,
            machine_count=machine_count,
            sim_time=0.0,
        )

    def tick(self, sim_time: float, progress_pct: float) -> None:
        self._emit(
            SimulationEventType.TICK,
            sim_time=sim_time,
            progress_pct=round(progress_pct, 2),
        )

    def node_state(self, machine_snapshot: dict[str, Any]) -> None:
        self._emit(
            SimulationEventType.NODE_STATE,
            sim_time=machine_snapshot.get("sim_time"),
            node_id=machine_snapshot["code"],
            machine=machine_snapshot,
            state=machine_snapshot["status"],
        )

    def metric(self, name: str, value: float | int, payload: dict[str, Any] | None = None) -> None:
        self._emit(
            SimulationEventType.METRIC,
            name=name,
            value=value,
            payload=payload or {},
        )

    def completed(self, sim_time: float, summary: dict[str, Any]) -> None:
        self._emit(
            SimulationEventType.COMPLETED,
            message=f"Simulation completed for {self.order_number}",
            sim_time=sim_time,
            summary=summary,
        )

    def error(self, message: str, payload: dict[str, Any] | None = None) -> None:
        self._emit(
            SimulationEventType.ERROR,
            message=message,
            payload=payload or {},
        )

    def stopped(self, sim_time: float) -> None:
        self._emit(
            SimulationEventType.STOPPED,
            message=f"Simulation stopped for {self.order_number}",
            sim_time=sim_time,
        )

    @property
    def events(self) -> list[dict[str, Any]]:
        return list(self._events)
