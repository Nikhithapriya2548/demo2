"""Production order CRUD endpoints."""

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
from app.models.cable_type import CableType
from app.models.enums import OrderPriority, OrderStatus, UserRole
from app.models.production_order import ProductionOrder
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.production_order import (
    ProductionOrderCreate,
    ProductionOrderResponse,
    ProductionOrderUpdate,
)

router = APIRouter()


def _order_query() -> select:
    return select(ProductionOrder).options(
        selectinload(ProductionOrder.cable_type),
        selectinload(ProductionOrder.created_by),
    )


async def _ensure_cable_type_exists(db: AsyncSession, cable_type_id: uuid.UUID) -> None:
    result = await db.execute(select(CableType.id).where(CableType.id == cable_type_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cable type not found")


@router.get(
    "",
    response_model=PaginatedResponse[ProductionOrderResponse],
    summary="List production orders",
    description="Returns paginated production orders with cable type and creator details.",
)
async def list_production_orders(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
    pagination: Annotated[PaginationDep, Depends()],
    status_filter: OrderStatus | None = Query(default=None, alias="status"),
    priority: OrderPriority | None = Query(default=None),
    cable_type_id: uuid.UUID | None = Query(default=None),
    search: str | None = Query(default=None, description="Filter by order number"),
) -> PaginatedResponse[ProductionOrderResponse]:
    stmt = _order_query().order_by(ProductionOrder.created_at.desc())
    if status_filter is not None:
        stmt = stmt.where(ProductionOrder.status == status_filter)
    if priority is not None:
        stmt = stmt.where(ProductionOrder.priority == priority)
    if cable_type_id is not None:
        stmt = stmt.where(ProductionOrder.cable_type_id == cable_type_id)
    if search:
        stmt = stmt.where(ProductionOrder.order_number.ilike(f"%{search.strip()}%"))

    items, total = await paginate(db, stmt, skip=pagination.skip, limit=pagination.limit)
    return paginated_response(items, total, pagination.skip, pagination.limit)


@router.post(
    "",
    response_model=ProductionOrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create production order",
    description="Creates a production order. Operators can only create draft orders.",
)
async def create_production_order(
    payload: ProductionOrderCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ProductionOrder:
    if current_user.role == UserRole.OPERATOR and payload.status != OrderStatus.DRAFT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operators can only create draft production orders",
        )

    await _ensure_cable_type_exists(db, payload.cable_type_id)

    order = ProductionOrder(
        **payload.model_dump(),
        created_by_user_id=current_user.id,
    )
    db.add(order)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Order number already exists") from exc

    result = await db.execute(_order_query().where(ProductionOrder.id == order.id))
    return result.scalar_one()


@router.get(
    "/{order_id}",
    response_model=ProductionOrderResponse,
    summary="Get production order",
)
async def get_production_order(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> ProductionOrder:
    result = await db.execute(_order_query().where(ProductionOrder.id == order_id))
    order = result.scalar_one_or_none()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production order not found")
    return order


@router.patch(
    "/{order_id}",
    response_model=ProductionOrderResponse,
    summary="Update production order",
)
async def update_production_order(
    order_id: uuid.UUID,
    payload: ProductionOrderUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> ProductionOrder:
    result = await db.execute(_order_query().where(ProductionOrder.id == order_id))
    order = result.scalar_one_or_none()
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production order not found")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    if current_user.role == UserRole.OPERATOR:
        if order.created_by_user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operators can only update their own production orders",
            )
        if order.status != OrderStatus.DRAFT:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operators can only update draft production orders",
            )
        forbidden_fields = {"status", "started_at", "completed_at"}
        if forbidden_fields.intersection(updates):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Operators cannot change order status or timestamps",
            )

    if "cable_type_id" in updates:
        await _ensure_cable_type_exists(db, updates["cable_type_id"])

    for field, value in updates.items():
        setattr(order, field, value)

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Order number already exists") from exc

    result = await db.execute(_order_query().where(ProductionOrder.id == order_id))
    return result.scalar_one()


@router.delete(
    "/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete production order",
    description="Deletes a production order and cascades related workflow steps and reports.",
)
async def delete_production_order(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> None:
    order = await get_or_404(db, ProductionOrder, order_id, detail="Production order not found")
    await db.delete(order)
    await db.commit()
