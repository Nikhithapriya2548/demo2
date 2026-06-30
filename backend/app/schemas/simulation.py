"""Simulation API schemas."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.services.simulation.machines import SimulationMachineKind


class SimulationStartRequest(BaseModel):
    production_order_id: uuid.UUID
    speed_multiplier: float = Field(default=1.0, gt=0, le=100, examples=[1.0])
    random_seed: int | None = Field(default=None, description="Optional seed for reproducible failures")


class SimulationMaintenanceRequest(BaseModel):
    machine_kind: SimulationMachineKind
    enabled: bool = Field(description="Enable or disable maintenance mode for a machine")


class MachineLiveStatus(BaseModel):
    machine_kind: str
    code: str
    name: str
    status: str
    maintenance_mode: bool
    queue_length: int
    queue_capacity: int
    failure_probability: float
    processing_time_sec: float
    time_per_unit_sec: float
    current_order_id: str | None = None
    jobs_processed: int
    failure_count: int
    sequence_order: int
    sim_time: float | None = None


class SimulationSessionResponse(BaseModel):
    session_id: str
    production_order_id: uuid.UUID
    order_number: str
    quantity_m: int
    speed_multiplier: float
    status: str
    progress_pct: float
    sim_time: float
    started_at: datetime
    finished_at: datetime | None = None
    error_message: str | None = None
    machines: list[MachineLiveStatus]


class SimulationMachineCatalogItem(BaseModel):
    machine_kind: SimulationMachineKind
    code: str
    name: str
    processing_time_sec: float
    time_per_unit_sec: float
    queue_capacity: int
    failure_probability: float
    sequence_order: int


class SimulationEventResponse(BaseModel):
    type: str
    session_id: str | None = None
    production_order_id: str | None = None
    order_number: str | None = None
    timestamp: str | None = None
    message: str | None = None
    payload: dict[str, Any] | None = None
