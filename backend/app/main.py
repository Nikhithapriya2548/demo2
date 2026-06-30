"""FastAPI application entry point."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import get_settings
from app.websockets.router import ws_router

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup hooks (migrations, connection pools, etc.) go here.
    yield
    # Shutdown hooks go here.


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
    description=(
        "REST API for the Cable Automation Workflow Simulator. "
        "Provides authenticated CRUD operations for production orders, cable types, "
        "machines, workflow steps, and reports."
    ),
    openapi_tags=[
        {"name": "Authentication", "description": "Login, registration, and JWT token management."},
        {"name": "Production Orders", "description": "Manage cable production orders and scheduling."},
        {"name": "Cable Management", "description": "CRUD operations for cable type catalog."},
        {"name": "Machine Management", "description": "CRUD operations for shop-floor machines."},
        {"name": "Workflow Management", "description": "Production workflow steps tied to orders."},
        {"name": "Workflow Engine", "description": "Workflow execution with routing, inspection, rework, and scrap."},
        {"name": "Workflow Templates", "description": "Configurable per-cable-type workflow definitions."},
        {"name": "Reports", "description": "Generate and manage production and quality reports."},
        {"name": "Simulations", "description": "Simulation session control (implementation pending)."},
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api")
app.include_router(ws_router)


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok", "version": settings.app_version}
