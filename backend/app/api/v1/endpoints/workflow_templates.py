"""Cable workflow template CRUD endpoints."""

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
from app.models.cable_workflow_step_template import CableWorkflowStepTemplate
from app.models.cable_workflow_template import CableWorkflowTemplate
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import PaginatedResponse
from app.schemas.workflow_engine import (
    WorkflowStepTemplateCreate,
    WorkflowStepTemplateResponse,
    WorkflowStepTemplateUpdate,
    WorkflowTemplateCreate,
    WorkflowTemplateResponse,
    WorkflowTemplateUpdate,
)

router = APIRouter()


def _template_query() -> select:
    return select(CableWorkflowTemplate).options(
        selectinload(CableWorkflowTemplate.steps).selectinload(CableWorkflowStepTemplate.machine),
    )


async def _ensure_cable_type(db: AsyncSession, cable_type_id: uuid.UUID) -> None:
    result = await db.execute(select(CableType.id).where(CableType.id == cable_type_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cable type not found")


def _validate_template_steps(steps: list, entry_step_key: str) -> None:
    keys = {step.step_key for step in steps}
    if entry_step_key not in keys:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="entry_step_key must match a defined step",
        )
    if len(keys) != len(steps):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Duplicate step_key values")


@router.get(
    "",
    response_model=PaginatedResponse[WorkflowTemplateResponse],
    summary="List workflow templates",
)
async def list_workflow_templates(
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
    pagination: Annotated[PaginationDep, Depends()],
    cable_type_id: uuid.UUID | None = Query(default=None),
    is_active: bool | None = Query(default=None),
) -> PaginatedResponse[WorkflowTemplateResponse]:
    stmt = _template_query().order_by(CableWorkflowTemplate.created_at.desc())
    if cable_type_id is not None:
        stmt = stmt.where(CableWorkflowTemplate.cable_type_id == cable_type_id)
    if is_active is not None:
        stmt = stmt.where(CableWorkflowTemplate.is_active.is_(is_active))

    items, total = await paginate(db, stmt, skip=pagination.skip, limit=pagination.limit)
    return paginated_response(items, total, pagination.skip, pagination.limit)


@router.post(
    "",
    response_model=WorkflowTemplateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create cable workflow template",
    description="Defines configurable sequential and conditional steps for a cable type.",
)
async def create_workflow_template(
    payload: WorkflowTemplateCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> CableWorkflowTemplate:
    await _ensure_cable_type(db, payload.cable_type_id)
    _validate_template_steps(payload.steps, payload.entry_step_key)

    template = CableWorkflowTemplate(
        cable_type_id=payload.cable_type_id,
        name=payload.name,
        description=payload.description,
        version=payload.version,
        is_active=payload.is_active,
        entry_step_key=payload.entry_step_key,
    )
    db.add(template)
    await db.flush()

    for step in payload.steps:
        db.add(
            CableWorkflowStepTemplate(
                template_id=template.id,
                step_key=step.step_key,
                name=step.name,
                step_kind=step.step_kind,
                step_type=step.step_type,
                machine_id=step.machine_id,
                sequence_order=step.sequence_order,
                planned_duration_min=step.planned_duration_min,
                parameters=step.parameters,
                routing=step.routing.model_dump(),
                rework_target_step_key=step.rework_target_step_key,
                max_rework_attempts=step.max_rework_attempts,
                inspection_criteria=step.inspection_criteria,
            )
        )

    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Workflow template version already exists") from exc

    result = await db.execute(_template_query().where(CableWorkflowTemplate.id == template.id))
    return result.scalar_one()


@router.get(
    "/cable-types/{cable_type_id}/active",
    response_model=WorkflowTemplateResponse,
    summary="Get active template for cable type",
)
async def get_active_template_for_cable_type(
    cable_type_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> CableWorkflowTemplate:
    result = await db.execute(
        _template_query()
        .where(
            CableWorkflowTemplate.cable_type_id == cable_type_id,
            CableWorkflowTemplate.is_active.is_(True),
        )
        .order_by(CableWorkflowTemplate.version.desc())
    )
    template = result.scalar_one_or_none()
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No active workflow template found")
    return template


@router.get(
    "/{template_id}",
    response_model=WorkflowTemplateResponse,
    summary="Get workflow template",
)
async def get_workflow_template(
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> CableWorkflowTemplate:
    result = await db.execute(_template_query().where(CableWorkflowTemplate.id == template_id))
    template = result.scalar_one_or_none()
    if template is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow template not found")
    return template


@router.patch(
    "/{template_id}",
    response_model=WorkflowTemplateResponse,
    summary="Update workflow template",
)
async def update_workflow_template(
    template_id: uuid.UUID,
    payload: WorkflowTemplateUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> CableWorkflowTemplate:
    template = await get_or_404(db, CableWorkflowTemplate, template_id, detail="Workflow template not found")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    for field, value in updates.items():
        setattr(template, field, value)

    await db.commit()
    result = await db.execute(_template_query().where(CableWorkflowTemplate.id == template_id))
    return result.scalar_one()


@router.post(
    "/{template_id}/steps",
    response_model=WorkflowStepTemplateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add step to workflow template",
)
async def add_template_step(
    template_id: uuid.UUID,
    payload: WorkflowStepTemplateCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> CableWorkflowStepTemplate:
    await get_or_404(db, CableWorkflowTemplate, template_id, detail="Workflow template not found")

    step = CableWorkflowStepTemplate(
        template_id=template_id,
        step_key=payload.step_key,
        name=payload.name,
        step_kind=payload.step_kind,
        step_type=payload.step_type,
        machine_id=payload.machine_id,
        sequence_order=payload.sequence_order,
        planned_duration_min=payload.planned_duration_min,
        parameters=payload.parameters,
        routing=payload.routing.model_dump(),
        rework_target_step_key=payload.rework_target_step_key,
        max_rework_attempts=payload.max_rework_attempts,
        inspection_criteria=payload.inspection_criteria,
    )
    db.add(step)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(exc, detail="Step key already exists in template") from exc
    await db.refresh(step)
    return step


@router.patch(
    "/steps/{step_id}",
    response_model=WorkflowStepTemplateResponse,
    summary="Update workflow template step",
)
async def update_template_step(
    step_id: uuid.UUID,
    payload: WorkflowStepTemplateUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> CableWorkflowStepTemplate:
    step = await get_or_404(db, CableWorkflowStepTemplate, step_id, detail="Template step not found")
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update")

    if "routing" in updates and updates["routing"] is not None:
        updates["routing"] = updates["routing"].model_dump()

    for field, value in updates.items():
        setattr(step, field, value)

    await db.commit()
    await db.refresh(step)
    return step


@router.delete(
    "/{template_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete workflow template",
)
async def delete_workflow_template(
    template_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(require_roles(UserRole.ADMIN, UserRole.SUPERVISOR))],
) -> None:
    template = await get_or_404(db, CableWorkflowTemplate, template_id, detail="Workflow template not found")
    await db.delete(template)
    try:
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise handle_integrity_error(
            exc,
            detail="Cannot delete template referenced by workflow executions",
        ) from exc
