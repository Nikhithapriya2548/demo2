"""Version 1 API router."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    cable_types,
    machines,
    production_orders,
    reports,
    simulations,
    workflow_executions,
    workflow_templates,
    workflows,
)

v1_router = APIRouter()
v1_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
v1_router.include_router(
    cable_types.router,
    prefix="/cable-types",
    tags=["Cable Management"],
)
v1_router.include_router(
    machines.router,
    prefix="/machines",
    tags=["Machine Management"],
)
v1_router.include_router(
    production_orders.router,
    prefix="/production-orders",
    tags=["Production Orders"],
)
v1_router.include_router(
    workflows.router,
    prefix="/workflows",
    tags=["Workflow Management"],
)
v1_router.include_router(
    workflow_executions.router,
    prefix="/workflows",
    tags=["Workflow Engine"],
)
v1_router.include_router(
    workflow_templates.router,
    prefix="/workflow-templates",
    tags=["Workflow Templates"],
)
v1_router.include_router(
    reports.router,
    prefix="/reports",
    tags=["Reports"],
)
v1_router.include_router(simulations.router, prefix="/simulations", tags=["Simulations"])
