"""Workflow execution engine endpoints."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import get_current_active_user
from app.database import get_db
from app.models.production_order import ProductionOrder
from app.models.user import User
from app.models.workflow_execution import WorkflowExecution
from app.models.workflow_step import WorkflowStep
from app.schemas.workflow_engine import (
    WorkflowAdvanceRequest,
    WorkflowExecutionResponse,
    WorkflowInspectionRequest,
    WorkflowInstantiateRequest,
    WorkflowReworkRequest,
    WorkflowRuntimeStepResponse,
    WorkflowScrapRequest,
)
from app.services.workflow.engine import (
    WorkflowEngineError,
    WorkflowNotFoundError,
    workflow_engine,
)

router = APIRouter()


async def _load_execution_response(
    db: AsyncSession,
    production_order_id: uuid.UUID,
) -> WorkflowExecutionResponse:
    result = await db.execute(
        select(WorkflowExecution)
        .options(
            selectinload(WorkflowExecution.production_order).selectinload(
                ProductionOrder.workflow_steps
            ).selectinload(WorkflowStep.machine),
            selectinload(WorkflowExecution.template),
        )
        .where(WorkflowExecution.production_order_id == production_order_id)
    )
    execution = result.scalar_one_or_none()
    if execution is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workflow execution not found")

    steps = sorted(execution.production_order.workflow_steps, key=lambda step: step.sequence_order)
    return WorkflowExecutionResponse(
        id=execution.id,
        production_order_id=execution.production_order_id,
        template_id=execution.template_id,
        status=execution.status,
        current_step_key=execution.current_step_key,
        context=execution.context,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
        updated_at=execution.updated_at,
        steps=[WorkflowRuntimeStepResponse.model_validate(step) for step in steps],
    )


def _handle_engine_error(exc: WorkflowEngineError) -> HTTPException:
    if isinstance(exc, WorkflowNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc))
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post(
    "/executions/instantiate",
    response_model=WorkflowExecutionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Instantiate workflow for production order",
    description="Creates runtime steps from the cable type's active workflow template.",
)
async def instantiate_workflow(
    payload: WorkflowInstantiateRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    try:
        await workflow_engine.instantiate(
            db,
            payload.production_order_id,
            template_id=payload.template_id,
            replace_existing=payload.replace_existing,
        )
        await db.commit()
    except WorkflowEngineError as exc:
        await db.rollback()
        raise _handle_engine_error(exc) from exc

    return await _load_execution_response(db, payload.production_order_id)


@router.post(
    "/executions/{order_id}/start",
    response_model=WorkflowExecutionResponse,
    summary="Start workflow execution",
)
async def start_workflow(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    try:
        await workflow_engine.start(db, order_id)
        await db.commit()
    except WorkflowEngineError as exc:
        await db.rollback()
        raise _handle_engine_error(exc) from exc

    return await _load_execution_response(db, order_id)


@router.get(
    "/executions/{order_id}",
    response_model=WorkflowExecutionResponse,
    summary="Get workflow execution state",
)
async def get_workflow_execution(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    return await _load_execution_response(db, order_id)


@router.post(
    "/executions/{order_id}/advance",
    response_model=WorkflowExecutionResponse,
    summary="Advance sequential workflow step",
)
async def advance_workflow_step(
    order_id: uuid.UUID,
    payload: WorkflowAdvanceRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    try:
        await workflow_engine.advance_step(
            db,
            order_id,
            step_key=payload.step_key,
            actual_duration_min=payload.actual_duration_min,
            context_updates=payload.context_updates,
        )
        await db.commit()
    except WorkflowEngineError as exc:
        await db.rollback()
        raise _handle_engine_error(exc) from exc

    return await _load_execution_response(db, order_id)


@router.post(
    "/executions/{order_id}/inspect",
    response_model=WorkflowExecutionResponse,
    summary="Submit quality inspection result",
    description="Routes to pass/fail/rework/scrap paths based on template conditional routing.",
)
async def inspect_workflow_step(
    order_id: uuid.UUID,
    payload: WorkflowInspectionRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    try:
        await workflow_engine.submit_inspection(
            db,
            order_id,
            step_key=payload.step_key,
            passed=payload.passed,
            metrics=payload.metrics,
            actual_duration_min=payload.actual_duration_min,
        )
        await db.commit()
    except WorkflowEngineError as exc:
        await db.rollback()
        raise _handle_engine_error(exc) from exc

    return await _load_execution_response(db, order_id)


@router.post(
    "/executions/{order_id}/rework",
    response_model=WorkflowExecutionResponse,
    summary="Trigger rework routing",
)
async def rework_workflow(
    order_id: uuid.UUID,
    payload: WorkflowReworkRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    try:
        await workflow_engine.trigger_rework(
            db,
            order_id,
            from_step_key=payload.from_step_key,
            target_step_key=payload.target_step_key,
            reason=payload.reason,
        )
        await db.commit()
    except WorkflowEngineError as exc:
        await db.rollback()
        raise _handle_engine_error(exc) from exc

    return await _load_execution_response(db, order_id)


@router.post(
    "/executions/{order_id}/scrap",
    response_model=WorkflowExecutionResponse,
    summary="Scrap production order workflow",
)
async def scrap_workflow(
    order_id: uuid.UUID,
    payload: WorkflowScrapRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    try:
        await workflow_engine.trigger_scrap(
            db,
            order_id,
            from_step_key=payload.from_step_key,
            reason=payload.reason,
        )
        await db.commit()
    except WorkflowEngineError as exc:
        await db.rollback()
        raise _handle_engine_error(exc) from exc

    return await _load_execution_response(db, order_id)


@router.post(
    "/executions/{order_id}/complete",
    response_model=WorkflowExecutionResponse,
    summary="Complete workflow",
)
async def complete_workflow(
    order_id: uuid.UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
    _: Annotated[User, Depends(get_current_active_user)],
) -> WorkflowExecutionResponse:
    try:
        await workflow_engine.complete(db, order_id)
        await db.commit()
    except WorkflowEngineError as exc:
        await db.rollback()
        raise _handle_engine_error(exc) from exc

    return await _load_execution_response(db, order_id)
