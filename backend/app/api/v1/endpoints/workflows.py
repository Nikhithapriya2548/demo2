"""Workflow step CRUD endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import PaginationDep, get_current_active_user, require_roles
from app.api.utils import get_or_404, handle_integrity_error, paginate, paginated_response
from app.database import get_db
from app.models.enums import UserRole, WorkflowStepStatus, WorkflowStepType
from app.models.machine import Machine
from app.models.production_order import ProductionOrder
from app.models.user import User
from app.models.workflow_step import WorkflowStep
from app.schemas.common import PaginatedResponse
from app.schemas.workflow_step import WorkflowStepCreate, WorkflowStepResponse, WorkflowStepUpdate

router = APIRouter()


def _step_query() -> select:
    return select(WorkflowStep).options(selectinload(WorkflowStep.machine))


async def _ensure_order_exists(db: AsyncSession, order_id: uuid.UUID) -> ProductionOrder:
    return await get_or_404(db, ProductionOrder, order_id, detail="Production order not found")


async def _ensure_machine_exists(db: AsyncSession, machine_id: uuid.UUID) -> None:
    result = await db.execute(select(Machine.id).where(Machine.id == machine_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Machine not found")


@router.get(
    "",
    response_model=PaginatedResponse[WorkflowStepResponse],
    summary="List workflow steps",
    description="Returns paginated workflow steps across all production orders.",
)
async def list_workflow_steps(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
    pagination: Annotated[PaginationDep, Depends()],
    production_order_id: uuid.UUID | None = Query(default=None),
    step_type: WorkflowStepType | None = Query(default=None),
    status_filter: WorkflowStepStatus | None = Query(default=None, alias="status"),
    machine_id: uuid.UUID | None = Query(default=None),
) -> PaginatedResponse[WorkflowStepResponse]:
    stmt = _step_query().order_by(
        WorkflowStep.production_order_id.asc(),
        WorkflowStep.sequence_order.asc(),
    )
    if production_order_id is not None:
        stmt = stmt.where(WorkflowStep.production_order_id == production_order_id)
    if step_type is not None:
        stmt = stmt.where(WorkflowStep.step_type == step_type)
    if status_filter is not None:
        stmt = stmt.where(WorkflowStep.status == status_filter)
    if machine_id is not None:
        stmt = stmt.where(WorkflowStep.machine_id == machine_id)

    items, total = await paginate(db, stmt, skip=pagination.skip, limit=pagination.limit)
    return paginated_response(items, total, pagination.skip, pagination.limit)


@router.get(
    "/production-orders/{order_id}/steps",
    response_model=list[WorkflowStepResponse],
    summary="List steps for production order",
    description="Returns all workflow steps for a specific production order ordered by sequence.",
)
async def list_order_workflow_steps(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> list[WorkflowStep]:
    await _ensure_order_exists(db, order_id)
    result = await db.execute(
        _step_query()
        .where(WorkflowStep.production_order_id == order_id)
        .order_by(WorkflowStep.sequence_order.asc())
    )
    return list(result.scalars().all())


@router.post(
    "/production-orders/{order_id}/steps",
    response_model=WorkflowStepResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create workflow step",
    description="Adds a workflow step to a production order. Requires admin or supervisor role.",
)
async def create_workflow_step(
    order_id: uuid.UUID,
    payload: WorkflowStepCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> WorkflowStep:
    await _ensure_order_exists(db, order_id)
    await _ensure_machine_exists(db, payload.machine_id)

    step = WorkflowStep(production_order_id=order_id, **payload.model_dump())
    db.add(step)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(
            exc,
            detail="Sequence order already exists for this production order",
        ) from exc

    result = await db.execute(_step_query().where(WorkflowStep.id == step.id))
    return result.scalar_one()


@router.get(
    "/{step_id}",
    response_model=WorkflowStepResponse,
    summary="Get workflow step",
)
async def get_workflow_step(
    step_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowStep:
    result = await db.execute(_step_query().where(WorkflowStep.id == step_id))
    step = result.scalar_one_or_none()
    if step is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow step not found")
    return step


@router.patch(
    "/{step_id}",
    response_model=WorkflowStepResponse,
    summary="Update workflow step",
)
async def update_workflow_step(
    step_id: uuid.UUID,
    payload: WorkflowStepUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowStep:
    result = await db.execute(_step_query().where(WorkflowStep.id == step_id))
    step = result.scalar_one_or_none()
    if step is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow step not found")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    if current_user.role == UserRole.OPERATOR:
        allowed = {"status", "actual_duration_min"}
        if set(updates) - allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operators can only update step status and actual duration",
            )
    elif current_user.role not in {UserRole.ADMIN, UserRole.SUPERVISOR}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")

    if "machine_id" in updates:
        await _ensure_machine_exists(db, updates["machine_id"])

    for field, value in updates.items():
        setattr(step, field, value)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(
            exc,
            detail="Sequence order already exists for this production order",
        ) from exc

    result = await db.execute(_step_query().where(WorkflowStep.id == step_id))
    return result.scalar_one()


@router.delete(
    "/{step_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete workflow step",
)
async def delete_workflow_step(
    step_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> None:
    step = await get_or_404(db, WorkflowStep, step_id, detail="Workflow step not found")
    await db.delete(step)
    await db.commit()
