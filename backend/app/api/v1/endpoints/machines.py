"""Machine CRUD endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import PaginationDep, get_current_active_user, require_roles
from app.api.utils import get_or_404, handle_integrity_error, paginate, paginated_response
from app.database import get_db
from app.models.enums import MachineStatus, MachineType, UserRole
from app.models.machine import Machine
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.machine import MachineCreate, MachineResponse, MachineUpdate

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[MachineResponse],
    summary="List machines",
    description="Returns a paginated list of machines with optional filters.",
)
async def list_machines(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
    pagination: Annotated[PaginationDep, Depends()],
    machine_type: MachineType | None = Query(default=None),
    status: MachineStatus | None = Query(default=None),
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None, description="Filter by code or name"),
) -> PaginatedResponse[MachineResponse]:
    stmt = select(Machine).order_by(Machine.code.asc())
    if machine_type is not None:
        stmt = stmt.where(Machine.machine_type == machine_type)
    if status is not None:
        stmt = stmt.where(Machine.status == status)
    if is_active is not None:
        stmt = stmt.where(Machine.is_active == is_active)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Machine.code.ilike(pattern) | Machine.name.ilike(pattern))

    items, total = await paginate(db, stmt, skip=pagination.skip, limit=pagination.limit)
    return paginated_response(items, total, pagination.skip, pagination.limit)


@router.post(
    "",
    response_model=MachineResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create machine",
    description="Creates a new machine. Requires admin or supervisor role.",
)
async def create_machine(
    payload: MachineCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> Machine:
    machine = Machine(**payload.model_dump())
    db.add(machine)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Machine code already exists") from exc
    await db.refresh(machine)
    return machine


@router.get(
    "/{machine_id}",
    response_model=MachineResponse,
    summary="Get machine",
)
async def get_machine(
    machine_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> Machine:
    return await get_or_404(db, Machine, machine_id, detail="Machine not found")


@router.patch(
    "/{machine_id}",
    response_model=MachineResponse,
    summary="Update machine",
)
async def update_machine(
    machine_id: uuid.UUID,
    payload: MachineUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> Machine:
    machine = await get_or_404(db, Machine, machine_id, detail="Machine not found")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    for field, value in updates.items():
        setattr(machine, field, value)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Machine code already exists") from exc
    await db.refresh(machine)
    return machine


@router.delete(
    "/{machine_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete machine",
    description="Deletes a machine. Fails if referenced by workflow steps.",
)
async def delete_machine(
    machine_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> None:
    machine = await get_or_404(db, Machine, machine_id, detail="Machine not found")
    await db.delete(machine)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(
            exc,
            detail="Cannot delete machine referenced by workflow steps",
        ) from exc
