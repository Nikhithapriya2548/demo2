"""Report CRUD endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import PaginationDep, get_current_active_user, require_roles
from app.api.utils import get_or_404, paginate, paginated_response
from app.database import get_db
from app.models.enums import ReportType, UserRole
from app.models.production_order import ProductionOrder
from app.models.report import Report
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.report import ReportCreate, ReportResponse, ReportUpdate

router = APIRouter()


def _report_query() -> select:
    return select(Report).options(selectinload(Report.generated_by))


async def _ensure_order_exists(db: AsyncSession, order_id: uuid.UUID) -> None:
    result = await db.execute(select(ProductionOrder.id).where(ProductionOrder.id == order_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Production order not found")


@router.get(
    "",
    response_model=PaginatedResponse[ReportResponse],
    summary="List reports",
    description="Returns paginated reports with optional filters.",
)
async def list_reports(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
    pagination: Annotated[PaginationDep, Depends()],
    production_order_id: uuid.UUID | None = Query(default=None),
    report_type: ReportType | None = Query(default=None),
    search: str | None = Query(default=None, description="Filter by title"),
) -> PaginatedResponse[ReportResponse]:
    stmt = _report_query().order_by(Report.generated_at.desc())
    if production_order_id is not None:
        stmt = stmt.where(Report.production_order_id == production_order_id)
    if report_type is not None:
        stmt = stmt.where(Report.report_type == report_type)
    if search:
        stmt = stmt.where(Report.title.ilike(f"%{search.strip()}%"))

    items, total = await paginate(db, stmt, skip=pagination.skip, limit=pagination.limit)
    return paginated_response(items, total, pagination.skip, pagination.limit)


@router.get(
    "/production-orders/{order_id}/reports",
    response_model=list[ReportResponse],
    summary="List reports for production order",
)
async def list_order_reports(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> list[Report]:
    await _ensure_order_exists(db, order_id)
    result = await db.execute(
        _report_query()
        .where(Report.production_order_id == order_id)
        .order_by(Report.generated_at.desc())
    )
    return list(result.scalars().all())


@router.post(
    "",
    response_model=ReportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create report",
    description="Generates a new report linked to a production order.",
)
async def create_report(
    payload: ReportCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Report:
    await _ensure_order_exists(db, payload.production_order_id)

    report = Report(
        **payload.model_dump(),
        generated_by_user_id=current_user.id,
    )
    db.add(report)
    await db.commit()

    result = await db.execute(_report_query().where(Report.id == report.id))
    return result.scalar_one()


@router.get(
    "/{report_id}",
    response_model=ReportResponse,
    summary="Get report",
)
async def get_report(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> Report:
    result = await db.execute(_report_query().where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")
    return report


@router.patch(
    "/{report_id}",
    response_model=ReportResponse,
    summary="Update report",
    description="Updates report metadata and content. Requires admin or supervisor role.",
)
async def update_report(
    report_id: uuid.UUID,
    payload: ReportUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> Report:
    result = await db.execute(_report_query().where(Report.id == report_id))
    report = result.scalar_one_or_none()
    if report is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found")

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    for field, value in updates.items():
        setattr(report, field, value)

    await db.commit()
    result = await db.execute(_report_query().where(Report.id == report_id))
    return result.scalar_one()


@router.delete(
    "/{report_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete report",
)
async def delete_report(
    report_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> None:
    report = await get_or_404(db, Report, report_id, detail="Report not found")
    await db.delete(report)
    await db.commit()
