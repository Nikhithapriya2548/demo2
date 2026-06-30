"""Cable type CRUD endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import PaginationDep, get_current_active_user, require_roles
from app.api.utils import get_or_404, handle_integrity_error, paginate, paginated_response
from app.database import get_db
from app.models.cable_type import CableType
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.cable_type import CableTypeCreate, CableTypeResponse, CableTypeUpdate
from app.schemas.common import PaginatedResponse

router = APIRouter()


@router.get(
    "",
    response_model=PaginatedResponse[CableTypeResponse],
    summary="List cable types",
    description="Returns a paginated list of cable types. All authenticated users can read.",
)
async def list_cable_types(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
    pagination: Annotated[PaginationDep, Depends()],
    search: str | None = Query(default=None, description="Filter by code or name"),
) -> PaginatedResponse[CableTypeResponse]:
    stmt = select(CableType).order_by(CableType.code.asc())
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(CableType.code.ilike(pattern) | CableType.name.ilike(pattern))

    items, total = await paginate(db, stmt, skip=pagination.skip, limit=pagination.limit)
    return paginated_response(items, total, pagination.skip, pagination.limit)


@router.post(
    "",
    response_model=CableTypeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create cable type",
    description="Creates a new cable type. Requires admin or supervisor role.",
)
async def create_cable_type(
    payload: CableTypeCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> CableType:
    cable_type = CableType(**payload.model_dump())
    db.add(cable_type)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Cable type code already exists") from exc
    await db.refresh(cable_type)
    return cable_type


@router.get(
    "/{cable_type_id}",
    response_model=CableTypeResponse,
    summary="Get cable type",
)
async def get_cable_type(
    cable_type_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> CableType:
    return await get_or_404(db, CableType, cable_type_id, detail="Cable type not found")


@router.patch(
    "/{cable_type_id}",
    response_model=CableTypeResponse,
    summary="Update cable type",
    description="Updates an existing cable type. Requires admin or supervisor role.",
)
async def update_cable_type(
    cable_type_id: uuid.UUID,
    payload: CableTypeUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> CableType:
    cable_type = await get_or_404(db, CableType, cable_type_id, detail="Cable type not found")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    for field, value in updates.items():
        setattr(cable_type, field, value)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Cable type code already exists") from exc
    await db.refresh(cable_type)
    return cable_type


@router.delete(
    "/{cable_type_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete cable type",
    description="Deletes a cable type. Fails if referenced by production orders.",
)
async def delete_cable_type(
    cable_type_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> None:
    cable_type = await get_or_404(db, CableType, cable_type_id, detail="Cable type not found")
    await db.delete(cable_type)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(
            exc,
            detail="Cannot delete cable type referenced by production orders",
        ) from exc
