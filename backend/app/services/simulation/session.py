"""Async simulation session manager."""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any, Callable, Coroutine

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models.enums import OrderStatus, SimulationEventType, WorkflowStepStatus
from app.models.production_order import ProductionOrder
from app.models.simulation_log import SimulationLog
from app.models.workflow_step import WorkflowStep
from app.services.simulation.engine import ProductionLineSimulator, SimulationRunStatus
from app.services.simulation.machines import SimulationMachineKind
from app.websockets.manager import manager as ws_manager

settings = get_settings()
EventHandler = Callable[[dict[str, Any]], Coroutine[Any, Any, None]]


@dataclass
class SimulationSession:
    session_id: str
    production_order_id: uuid.UUID
    order_number: str
    quantity_m: int
    speed_multiplier: float
    simulator: ProductionLineSimulator
    status: SimulationRunStatus = SimulationRunStatus.PENDING
    task: asyncio.Task | None = None
    started_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    finished_at: datetime | None = None
    error_message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "production_order_id": str(self.production_order_id),
            "order_number": self.order_number,
            "quantity_m": self.quantity_m,
            "speed_multiplier": self.speed_multiplier,
            "status": self.status.value,
            "progress_pct": round(self.simulator.progress_pct, 2),
            "sim_time": round(self.simulator.sim_time, 4),
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "error_message": self.error_message,
            "machines": self.simulator.machine_snapshots(),
        }


class SimulationSessionManager:
    def __init__(self) -> None:
        self._sessions: dict[str, SimulationSession] = {}

    @property
    def active_count(self) -> int:
        return sum(
            1
            for session in self._sessions.values()
            if session.status in {SimulationRunStatus.PENDING, SimulationRunStatus.RUNNING}
        )

    def list_sessions(self) -> list[dict[str, Any]]:
        return [session.to_dict() for session in self._sessions.values()]

    def get_session(self, session_id: str) -> SimulationSession | None:
        return self._sessions.get(session_id)

    async def start(
        self,
        db: AsyncSession,
        *,
        production_order_id: uuid.UUID,
        speed_multiplier: float = 1.0,
        random_seed: int | None = None,
    ) -> SimulationSession:
        if self.active_count >= settings.simulation_max_concurrent:
            raise RuntimeError(
                f"Maximum concurrent simulations ({settings.simulation_max_concurrent}) reached"
            )

        order = await self._load_order(db, production_order_id)
        if order.status in {OrderStatus.COMPLETED, OrderStatus.CANCELLED}:
            raise ValueError(f"Cannot simulate order in '{order.status.value}' status")

        session_id = str(uuid.uuid4())
        simulator = ProductionLineSimulator(
            session_id=session_id,
            production_order_id=str(order.id),
            order_number=order.order_number,
            quantity_m=order.quantity_m,
            speed_multiplier=speed_multiplier,
            tick_interval_sec=max(settings.simulation_default_tick_ms / 1000, 0.1),
            random_seed=random_seed,
        )

        session = SimulationSession(
            session_id=session_id,
            production_order_id=order.id,
            order_number=order.order_number,
            quantity_m=order.quantity_m,
            speed_multiplier=speed_multiplier,
            simulator=simulator,
        )
        self._sessions[session_id] = session

        loop = asyncio.get_running_loop()
        simulator.set_event_callback(
            lambda event: asyncio.run_coroutine_threadsafe(
                self._handle_event(session_id, event),
                loop,
            )
        )

        order.status = OrderStatus.IN_PROGRESS
        if order.started_at is None:
            order.started_at = datetime.now(UTC)
        await self._reset_workflow_steps(db, order)
        await db.commit()

        session.task = asyncio.create_task(self._run_session(session_id))
        return session

    async def stop(self, session_id: str) -> SimulationSession:
        session = self._require_session(session_id)
        if session.status not in {SimulationRunStatus.PENDING, SimulationRunStatus.RUNNING}:
            return session

        session.simulator.request_stop()
        if session.task is not None:
            try:
                await asyncio.wait_for(session.task, timeout=10.0)
            except TimeoutError:
                session.task.cancel()
        return session

    async def set_maintenance(
        self,
        session_id: str,
        machine_kind: SimulationMachineKind,
        enabled: bool,
    ) -> SimulationSession:
        session = self._require_session(session_id)
        if not session.simulator.set_maintenance(machine_kind, enabled):
            raise ValueError(f"Machine '{machine_kind.value}' not found in session")
        return session

    async def _run_session(self, session_id: str) -> None:
        session = self._require_session(session_id)
        session.status = SimulationRunStatus.RUNNING

        try:
            final_status = await asyncio.to_thread(session.simulator.run)
            session.status = final_status
            session.error_message = session.simulator.error_message
        except Exception as exc:  # noqa: BLE001
            session.status = SimulationRunStatus.FAILED
            session.error_message = str(exc)
        finally:
            session.finished_at = datetime.now(UTC)
            await self._finalize_order(session)

    async def _handle_event(self, session_id: str, event: dict[str, Any]) -> None:
        await ws_manager.broadcast(session_id, event)
        await self._persist_event(session_id, event)

    async def _persist_event(self, session_id: str, event: dict[str, Any]) -> None:
        session = self._sessions.get(session_id)
        if session is None:
            return

        event_type_value = event.get("type")
        try:
            event_type = SimulationEventType(event_type_value)
        except ValueError:
            return

        async with AsyncSessionLocal() as db:
            log = SimulationLog(
                production_order_id=session.production_order_id,
                event_type=event_type,
                sim_time=Decimal(str(event.get("sim_time", session.simulator.sim_time))),
                message=event.get("message"),
                payload={
                    key: value
                    for key, value in event.items()
                    if key not in {"type", "message", "sim_time", "timestamp"}
                },
            )
            db.add(log)
            await self._sync_workflow_from_event(db, session, event)
            await db.commit()

    async def _sync_workflow_from_event(
        self,
        db: AsyncSession,
        session: SimulationSession,
        event: dict[str, Any],
    ) -> None:
        if event.get("type") != "metric" or event.get("name") != "order_progress_pct":
            return

        payload = event.get("payload") or {}
        sequence_order = payload.get("completed_steps")
        if not sequence_order:
            return

        result = await db.execute(
            select(WorkflowStep).where(
                WorkflowStep.production_order_id == session.production_order_id,
                WorkflowStep.sequence_order == sequence_order,
            )
        )
        step = result.scalar_one_or_none()
        if step is not None:
            step.status = WorkflowStepStatus.COMPLETED

        next_result = await db.execute(
            select(WorkflowStep).where(
                WorkflowStep.production_order_id == session.production_order_id,
                WorkflowStep.sequence_order == sequence_order + 1,
            )
        )
        next_step = next_result.scalar_one_or_none()
        if next_step is not None and next_step.status == WorkflowStepStatus.PENDING:
            next_step.status = WorkflowStepStatus.IN_PROGRESS

    async def _finalize_order(self, session: SimulationSession) -> None:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(ProductionOrder).where(ProductionOrder.id == session.production_order_id)
            )
            order = result.scalar_one_or_none()
            if order is None:
                return

            if session.status == SimulationRunStatus.COMPLETED:
                order.status = OrderStatus.COMPLETED
                order.completed_at = datetime.now(UTC)
                await self._complete_remaining_steps(db, order.id)
            elif session.status == SimulationRunStatus.FAILED:
                order.status = OrderStatus.ON_HOLD
            elif session.status == SimulationRunStatus.STOPPED:
                order.status = OrderStatus.SCHEDULED

            await db.commit()

        await ws_manager.broadcast(
            session.session_id,
            {
                "type": "session_finished",
                "session_id": session.session_id,
                "status": session.status.value,
                "progress_pct": session.simulator.progress_pct,
                "sim_time": session.simulator.sim_time,
            },
        )

    async def _complete_remaining_steps(self, db: AsyncSession, order_id: uuid.UUID) -> None:
        result = await db.execute(
            select(WorkflowStep).where(WorkflowStep.production_order_id == order_id)
        )
        for step in result.scalars().all():
            if step.status not in {WorkflowStepStatus.COMPLETED, WorkflowStepStatus.SKIPPED}:
                step.status = WorkflowStepStatus.COMPLETED

    async def _reset_workflow_steps(self, db: AsyncSession, order: ProductionOrder) -> None:
        result = await db.execute(
            select(WorkflowStep)
            .where(WorkflowStep.production_order_id == order.id)
            .order_by(WorkflowStep.sequence_order.asc())
        )
        steps = list(result.scalars().all())
        if not steps:
            return

        for step in steps:
            step.status = WorkflowStepStatus.PENDING
        steps[0].status = WorkflowStepStatus.IN_PROGRESS

    async def _load_order(self, db: AsyncSession, order_id: uuid.UUID) -> ProductionOrder:
        result = await db.execute(
            select(ProductionOrder)
            .options(selectinload(ProductionOrder.workflow_steps))
            .where(ProductionOrder.id == order_id)
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise ValueError("Production order not found")
        return order

    def _require_session(self, session_id: str) -> SimulationSession:
        session = self._sessions.get(session_id)
        if session is None:
            raise KeyError(f"Simulation session '{session_id}' not found")
        return session


simulation_manager = SimulationSessionManager()
