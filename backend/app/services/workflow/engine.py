"""Workflow engine — template instantiation, routing, inspection, rework, scrap."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.cable_workflow_step_template import CableWorkflowStepTemplate
from app.models.cable_workflow_template import CableWorkflowTemplate
from app.models.enums import (
    OrderStatus,
    WorkflowExecutionStatus,
    WorkflowStepKind,
    WorkflowStepOutcome,
    WorkflowStepStatus,
)
from app.models.production_order import ProductionOrder
from app.models.workflow_execution import WorkflowExecution
from app.models.workflow_step import WorkflowStep
from app.services.workflow.routing import resolve_next_step_key


class WorkflowEngineError(Exception):
    """Base workflow engine error."""


class WorkflowNotFoundError(WorkflowEngineError):
    pass


class WorkflowStateError(WorkflowEngineError):
    pass


class WorkflowEngine:
    async def get_active_template(
        self,
        db: AsyncSession,
        cable_type_id: uuid.UUID,
    ) -> CableWorkflowTemplate:
        result = await db.execute(
            select(CableWorkflowTemplate)
            .options(selectinload(CableWorkflowTemplate.steps))
            .where(
                CableWorkflowTemplate.cable_type_id == cable_type_id,
                CableWorkflowTemplate.is_active.is_(True),
            )
            .order_by(CableWorkflowTemplate.version.desc())
        )
        template = result.scalar_one_or_none()
        if template is None:
            raise WorkflowNotFoundError("No active workflow template for this cable type")
        return template

    async def get_execution(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
    ) -> WorkflowExecution | None:
        result = await db.execute(
            select(WorkflowExecution)
            .options(
                selectinload(WorkflowExecution.template).selectinload(CableWorkflowTemplate.steps),
                selectinload(WorkflowExecution.production_order).selectinload(ProductionOrder.workflow_steps),
            )
            .where(WorkflowExecution.production_order_id == production_order_id)
        )
        return result.scalar_one_or_none()

    async def instantiate(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
        *,
        template_id: uuid.UUID | None = None,
        replace_existing: bool = False,
    ) -> WorkflowExecution:
        order = await self._load_order(db, production_order_id)
        existing = await self.get_execution(db, production_order_id)
        if existing is not None and not replace_existing:
            raise WorkflowStateError("Workflow execution already exists for this production order")

        if existing is not None and replace_existing:
            for step in list(order.workflow_steps):
                await db.delete(step)
            await db.delete(existing)
            await db.flush()

        if template_id is not None:
            template = await self._load_template(db, template_id)
        else:
            template = await self.get_active_template(db, order.cable_type_id)

        if not template.steps:
            raise WorkflowStateError("Workflow template has no steps defined")

        step_map = {step.step_key: step for step in template.steps}
        if template.entry_step_key not in step_map:
            raise WorkflowStateError("Template entry step is not defined")

        runtime_steps: list[WorkflowStep] = []
        for definition in sorted(template.steps, key=lambda item: item.sequence_order):
            runtime_steps.append(
                WorkflowStep(
                    production_order_id=order.id,
                    definition_id=definition.id,
                    step_key=definition.step_key,
                    step_kind=definition.step_kind,
                    machine_id=definition.machine_id,
                    sequence_order=definition.sequence_order,
                    step_type=definition.step_type,
                    status=WorkflowStepStatus.PENDING,
                    planned_duration_min=definition.planned_duration_min,
                    parameters=definition.parameters,
                )
            )
        db.add_all(runtime_steps)

        execution = WorkflowExecution(
            production_order_id=order.id,
            template_id=template.id,
            status=WorkflowExecutionStatus.PENDING,
            current_step_key=template.entry_step_key,
            context={
                "rework_counts": {},
                "quality_passed": None,
                "scrap": False,
            },
        )
        db.add(execution)
        await db.flush()
        return execution

    async def start(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
    ) -> WorkflowExecution:
        execution = await self.get_execution(db, production_order_id)
        if execution is None:
            execution = await self.instantiate(db, production_order_id)

        if execution.status not in {
            WorkflowExecutionStatus.PENDING,
            WorkflowExecutionStatus.ON_HOLD,
        }:
            raise WorkflowStateError(f"Cannot start workflow in '{execution.status.value}' status")

        execution.status = WorkflowExecutionStatus.RUNNING
        execution.started_at = datetime.now(UTC)
        execution.production_order.status = OrderStatus.IN_PROGRESS
        if execution.production_order.started_at is None:
            execution.production_order.started_at = execution.started_at

        await self._activate_step(db, execution, execution.current_step_key)
        await db.flush()
        return execution

    async def advance_step(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
        *,
        step_key: str | None = None,
        actual_duration_min: Decimal | None = None,
        context_updates: dict[str, Any] | None = None,
    ) -> WorkflowExecution:
        execution = await self._require_execution(db, production_order_id)
        current_key = step_key or execution.current_step_key
        if not current_key:
            raise WorkflowStateError("No active workflow step")

        step = self._find_runtime_step(execution, current_key)
        definition = self._find_definition(execution, current_key)

        if step.status not in {WorkflowStepStatus.IN_PROGRESS, WorkflowStepStatus.PENDING}:
            raise WorkflowStateError(f"Step '{current_key}' is not active")

        if context_updates:
            execution.context.update(context_updates)

        step.status = WorkflowStepStatus.COMPLETED
        step.outcome = WorkflowStepOutcome.PASSED
        if actual_duration_min is not None:
            step.actual_duration_min = actual_duration_min

        next_key = resolve_next_step_key(definition.routing, execution.context)
        return await self._transition(db, execution, current_key, next_key)

    async def submit_inspection(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
        *,
        step_key: str | None = None,
        passed: bool,
        metrics: dict[str, Any] | None = None,
        actual_duration_min: Decimal | None = None,
    ) -> WorkflowExecution:
        execution = await self._require_execution(db, production_order_id)
        current_key = step_key or execution.current_step_key
        if not current_key:
            raise WorkflowStateError("No active workflow step")

        step = self._find_runtime_step(execution, current_key)
        definition = self._find_definition(execution, current_key)

        if definition.step_kind != WorkflowStepKind.QUALITY_INSPECTION:
            raise WorkflowStateError(f"Step '{current_key}' is not a quality inspection step")

        inspection_result = {
            "passed": passed,
            "metrics": metrics or {},
            "criteria": definition.inspection_criteria or {},
            "inspected_at": datetime.now(UTC).isoformat(),
        }
        step.inspection_result = inspection_result
        execution.context["quality_passed"] = passed
        execution.context["last_inspection"] = inspection_result

        if actual_duration_min is not None:
            step.actual_duration_min = actual_duration_min

        if passed:
            step.status = WorkflowStepStatus.COMPLETED
            step.outcome = WorkflowStepOutcome.PASSED
            next_key = resolve_next_step_key(definition.routing, execution.context)
            return await self._transition(db, execution, current_key, next_key)

        step.outcome = WorkflowStepOutcome.FAILED
        rework_target = definition.rework_target_step_key
        rework_counts: dict[str, int] = execution.context.setdefault("rework_counts", {})
        attempt = rework_counts.get(current_key, 0) + 1
        rework_counts[current_key] = attempt
        step.rework_attempt = attempt

        if attempt > definition.max_rework_attempts:
            execution.context["scrap"] = True
            step.status = WorkflowStepStatus.SCRAPPED
            step.outcome = WorkflowStepOutcome.SCRAPPED
            scrap_key = self._find_step_key_by_kind(execution, WorkflowStepKind.SCRAP)
            return await self._transition(db, execution, current_key, scrap_key)

        step.status = WorkflowStepStatus.REWORK
        step.outcome = WorkflowStepOutcome.REWORK_REQUIRED
        next_key = rework_target or resolve_next_step_key(definition.routing, execution.context)
        return await self._transition(db, execution, current_key, next_key)

    async def trigger_rework(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
        *,
        from_step_key: str,
        target_step_key: str | None = None,
        reason: str | None = None,
    ) -> WorkflowExecution:
        execution = await self._require_execution(db, production_order_id)
        step = self._find_runtime_step(execution, from_step_key)
        definition = self._find_definition(execution, from_step_key)

        rework_counts: dict[str, int] = execution.context.setdefault("rework_counts", {})
        attempt = rework_counts.get(from_step_key, 0) + 1
        rework_counts[from_step_key] = attempt
        step.rework_attempt = attempt

        if attempt > definition.max_rework_attempts:
            return await self.trigger_scrap(
                db,
                production_order_id,
                from_step_key=from_step_key,
                reason=reason or "Maximum rework attempts exceeded",
            )

        step.status = WorkflowStepStatus.REWORK
        step.outcome = WorkflowStepOutcome.REWORK_REQUIRED
        execution.context["rework_reason"] = reason
        execution.context["quality_passed"] = False

        next_key = target_step_key or definition.rework_target_step_key
        if not next_key:
            raise WorkflowStateError("No rework target defined for this step")

        return await self._transition(db, execution, from_step_key, next_key)

    async def trigger_scrap(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
        *,
        from_step_key: str,
        reason: str | None = None,
    ) -> WorkflowExecution:
        execution = await self._require_execution(db, production_order_id)
        step = self._find_runtime_step(execution, from_step_key)

        step.status = WorkflowStepStatus.SCRAPPED
        step.outcome = WorkflowStepOutcome.SCRAPPED
        execution.context["scrap"] = True
        execution.context["scrap_reason"] = reason

        scrap_key = self._find_step_key_by_kind(execution, WorkflowStepKind.SCRAP)
        execution.status = WorkflowExecutionStatus.SCRAPPED
        execution.completed_at = datetime.now(UTC)
        execution.current_step_key = scrap_key
        execution.production_order.status = OrderStatus.ON_HOLD

        if scrap_key:
            scrap_step = self._find_runtime_step(execution, scrap_key)
            scrap_step.status = WorkflowStepStatus.COMPLETED
            scrap_step.outcome = WorkflowStepOutcome.SCRAPPED

        await self._skip_pending_steps(execution, scrap_key)
        await db.flush()
        return execution

    async def complete(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
    ) -> WorkflowExecution:
        execution = await self._require_execution(db, production_order_id)
        completion_key = self._find_step_key_by_kind(execution, WorkflowStepKind.COMPLETION)

        if completion_key:
            step = self._find_runtime_step(execution, completion_key)
            step.status = WorkflowStepStatus.COMPLETED
            step.outcome = WorkflowStepOutcome.PASSED
            execution.current_step_key = completion_key

        execution.status = WorkflowExecutionStatus.COMPLETED
        execution.completed_at = datetime.now(UTC)
        execution.production_order.status = OrderStatus.COMPLETED
        execution.production_order.completed_at = execution.completed_at

        for step in execution.production_order.workflow_steps:
            if step.status == WorkflowStepStatus.PENDING:
                step.status = WorkflowStepStatus.SKIPPED

        await db.flush()
        return execution

    async def _transition(
        self,
        db: AsyncSession,
        execution: WorkflowExecution,
        current_key: str,
        next_key: str | None,
    ) -> WorkflowExecution:
        if not next_key:
            return await self.complete(db, execution.production_order_id)

        next_definition = self._find_definition(execution, next_key)

        if next_definition.step_kind == WorkflowStepKind.COMPLETION:
            completion_step = self._find_runtime_step(execution, next_key)
            completion_step.status = WorkflowStepStatus.COMPLETED
            completion_step.outcome = WorkflowStepOutcome.PASSED
            return await self.complete(db, execution.production_order_id)

        if next_definition.step_kind == WorkflowStepKind.SCRAP:
            return await self.trigger_scrap(
                db,
                execution.production_order_id,
                from_step_key=current_key,
                reason="Routed to scrap step",
            )

        if next_definition.step_kind == WorkflowStepKind.REWORK:
            target = next_definition.rework_target_step_key or resolve_next_step_key(
                next_definition.routing,
                execution.context,
            )
            if target:
                await self._activate_step(db, execution, target)
                execution.current_step_key = target
                await db.flush()
                return execution

        await self._activate_step(db, execution, next_key)
        execution.current_step_key = next_key
        await db.flush()
        return execution

    async def _activate_step(
        self,
        db: AsyncSession,
        execution: WorkflowExecution,
        step_key: str,
    ) -> WorkflowStep:
        step = self._find_runtime_step(execution, step_key)
        definition = self._find_definition(execution, step_key)

        if definition.step_kind == WorkflowStepKind.REWORK:
            target = definition.rework_target_step_key
            if target:
                target_step = self._find_runtime_step(execution, target)
                target_step.status = WorkflowStepStatus.IN_PROGRESS
                target_step.rework_attempt = execution.context.get("rework_counts", {}).get(target, 0)
                return target_step

        step.status = WorkflowStepStatus.IN_PROGRESS
        return step

    async def _skip_pending_steps(
        self,
        execution: WorkflowExecution,
        except_key: str | None,
    ) -> None:
        for step in execution.production_order.workflow_steps:
            if step.step_key != except_key and step.status == WorkflowStepStatus.PENDING:
                step.status = WorkflowStepStatus.SKIPPED

    async def _load_order(self, db: AsyncSession, order_id: uuid.UUID) -> ProductionOrder:
        result = await db.execute(
            select(ProductionOrder)
            .options(selectinload(ProductionOrder.workflow_steps))
            .where(ProductionOrder.id == order_id)
        )
        order = result.scalar_one_or_none()
        if order is None:
            raise WorkflowNotFoundError("Production order not found")
        return order

    async def _load_template(self, db: AsyncSession, template_id: uuid.UUID) -> CableWorkflowTemplate:
        result = await db.execute(
            select(CableWorkflowTemplate)
            .options(selectinload(CableWorkflowTemplate.steps))
            .where(CableWorkflowTemplate.id == template_id)
        )
        template = result.scalar_one_or_none()
        if template is None:
            raise WorkflowNotFoundError("Workflow template not found")
        return template

    async def _require_execution(
        self,
        db: AsyncSession,
        production_order_id: uuid.UUID,
    ) -> WorkflowExecution:
        execution = await self.get_execution(db, production_order_id)
        if execution is None:
            raise WorkflowNotFoundError("Workflow execution not found")
        if execution.status not in {
            WorkflowExecutionStatus.RUNNING,
            WorkflowExecutionStatus.PENDING,
        }:
            raise WorkflowStateError(f"Workflow is not active ({execution.status.value})")
        return execution

    def _find_runtime_step(self, execution: WorkflowExecution, step_key: str) -> WorkflowStep:
        for step in execution.production_order.workflow_steps:
            if step.step_key == step_key:
                return step
        raise WorkflowNotFoundError(f"Runtime step '{step_key}' not found")

    def _find_definition(
        self,
        execution: WorkflowExecution,
        step_key: str,
    ) -> CableWorkflowStepTemplate:
        for definition in execution.template.steps:
            if definition.step_key == step_key:
                return definition
        raise WorkflowNotFoundError(f"Template step '{step_key}' not found")

    def _find_step_key_by_kind(
        self,
        execution: WorkflowExecution,
        kind: WorkflowStepKind,
    ) -> str | None:
        for definition in execution.template.steps:
            if definition.step_kind == kind:
                return definition.step_key
        return None


workflow_engine = WorkflowEngine()
