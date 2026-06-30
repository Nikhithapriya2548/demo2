"""Shared API utilities."""

import uuid
from typing import TypeVar

from fastapi import HTTPException, status
from sqlalchemy import Select, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas.common import PaginatedResponse

ModelT = TypeVar("ModelT")


async def get_or_404(
    db: AsyncSession,
    model: type[ModelT],
    resource_id: uuid.UUID,
    *,
    detail: str = "Resource not found",
) -> ModelT:
    result = await db.execute(select(model).where(model.id == resource_id))
    instance = result.scalar_one_or_none()
    if instance is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)
    return instance


async def paginate(
    db: AsyncSession,
    stmt: Select,
    *,
    skip: int,
    limit: int,
) -> tuple[list, int]:
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = int((await db.execute(count_stmt)).scalar_one())
    result = await db.execute(stmt.offset(skip).limit(limit))
    return list(result.scalars().all()), total


def paginated_response(items: list, total: int, skip: int, limit: int) -> PaginatedResponse:
    return PaginatedResponse(items=items, total=total, skip=skip, limit=limit)


def handle_integrity_error(exc: IntegrityError, *, detail: str) -> HTTPException:
    message = detail
    orig = getattr(exc, "orig", None)
    if orig is not None and getattr(orig, "pgcode", None) == "23505":
        message = "A record with the same unique value already exists"
    elif orig is not None and getattr(orig, "pgcode", None) == "23503":
        message = "Cannot complete operation because related records exist or reference is invalid"
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=message)
