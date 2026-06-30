"""Simulation control endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, require_roles
from app.database import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.simulation import (
    SimulationMachineCatalogItem,
    SimulationMaintenanceRequest,
    SimulationSessionResponse,
    SimulationStartRequest,
)
from app.services.simulation.machines import DEFAULT_SIMULATION_MACHINES
from app.services.simulation.session import simulation_manager

router = APIRouter()


def _session_response(session) -> SimulationSessionResponse:
    data = session.to_dict()
    return SimulationSessionResponse(
        session_id=data["session_id"],
        production_order_id=uuid.UUID(data["production_order_id"]),
        order_number=data["order_number"],
        quantity_m=data["quantity_m"],
        speed_multiplier=data["speed_multiplier"],
        status=data["status"],
        progress_pct=data["progress_pct"],
        sim_time=data["sim_time"],
        started_at=session.started_at,
        finished_at=session.finished_at,
        error_message=data["error_message"],
        machines=data["machines"],
    )


@router.get(
    "/machines/catalog",
    response_model=list[SimulationMachineCatalogItem],
    summary="List simulation machine definitions",
    description="Returns the default assembly-line machines used by the SimPy engine.",
)
async def list_simulation_machines(
    _: Annotated[User, Depends(get_current_active_user)],
) -> list[SimulationMachineCatalogItem]:
    return [
        SimulationMachineCatalogItem(
            machine_kind=config.kind,
            code=config.code,
            name=config.name,
            processing_time_sec=config.processing_time_sec,
            time_per_unit_sec=config.time_per_unit_sec,
            queue_capacity=config.queue_capacity,
            failure_probability=config.failure_probability,
            sequence_order=config.sequence_order,
        )
        for config in DEFAULT_SIMULATION_MACHINES
    ]


@router.post(
    "/start",
    response_model=SimulationSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start production order simulation",
    description=(
        "Starts a SimPy discrete-event simulation that processes the order through "
        "Cable Cutter → Wire Stripper → Crimp Machine → Label Printer → "
        "Electrical Tester → Packing."
    ),
)
async def start_simulation(
    payload: SimulationStartRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> SimulationSessionResponse:
    try:
        session = await simulation_manager.start(
            db,
            production_order_id=payload.production_order_id,
            speed_multiplier=payload.speed_multiplier,
            random_seed=payload.random_seed,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc)) from exc

    return _session_response(session)


@router.get(
    "",
    response_model=list[SimulationSessionResponse],
    summary="List simulation sessions",
)
async def list_simulations(
    _: Annotated[User, Depends(get_current_active_user)],
) -> list[SimulationSessionResponse]:
    sessions = simulation_manager.list_sessions()
    return [
        SimulationSessionResponse(
            session_id=item["session_id"],
            production_order_id=uuid.UUID(item["production_order_id"]),
            order_number=item["order_number"],
            quantity_m=item["quantity_m"],
            speed_multiplier=item["speed_multiplier"],
            status=item["status"],
            progress_pct=item["progress_pct"],
            sim_time=item["sim_time"],
            started_at=simulation_manager.get_session(item["session_id"]).started_at,
            finished_at=simulation_manager.get_session(item["session_id"]).finished_at,
            error_message=item["error_message"],
            machines=item["machines"],
        )
        for item in sessions
    ]


@router.get(
    "/{session_id}",
    response_model=SimulationSessionResponse,
    summary="Get simulation session status",
    description="Returns live machine statuses, queue lengths, and progress for a session.",
)
async def get_simulation(
    session_id: str,
    _: Annotated[User, Depends(get_current_active_user)],
) -> SimulationSessionResponse:
    session = simulation_manager.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation session not found")
    return _session_response(session)


@router.post(
    "/{session_id}/stop",
    response_model=SimulationSessionResponse,
    summary="Stop simulation session",
)
async def stop_simulation(
    session_id: str,
    _: Annotated[User, Depends(get_current_active_user)],
) -> SimulationSessionResponse:
    try:
        session = await simulation_manager.stop(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _session_response(session)


@router.patch(
    "/{session_id}/maintenance",
    response_model=SimulationSessionResponse,
    summary="Toggle machine maintenance mode",
    description="Puts a simulation machine into maintenance mode or returns it to service.",
)
async def set_machine_maintenance(
    session_id: str,
    payload: SimulationMaintenanceRequest,
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> SimulationSessionResponse:
    try:
        session = await simulation_manager.set_maintenance(
            session_id,
            payload.machine_kind,
            payload.enabled,
        )
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return _session_response(session)
