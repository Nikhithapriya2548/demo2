"""CRUD API endpoint tests."""

import uuid
from decimal import Decimal

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import get_password_hash
from app.database import get_db
from app.main import app
from app.models.cable_type import CableType
from app.models.cable_workflow_template import CableWorkflowTemplate
from app.models.enums import OrderStatus, UserRole
from app.models.machine import Machine
from app.models.production_order import ProductionOrder
from app.models.user import User

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def db_session():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        for table in (
            User.__table__,
            CableType.__table__,
            CableWorkflowTemplate.__table__,
            Machine.__table__,
            ProductionOrder.__table__,
        ):
            await conn.run_sync(lambda sync_conn, tbl=table: tbl.create(sync_conn, checkfirst=True))

    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as test_client:
        yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
async def admin_token(client: AsyncClient, db_session: AsyncSession) -> str:
    admin = User(
        id=uuid.uuid4(),
        email="admin@example.com",
        username="admin",
        hashed_password=get_password_hash("TestPass123!"),
        full_name="Admin User",
        role=UserRole.ADMIN,
    )
    db_session.add(admin)
    await db_session.commit()

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "TestPass123!"},
    )
    return response.json()["access_token"]


@pytest.fixture
async def operator_token(client: AsyncClient, db_session: AsyncSession) -> str:
    operator = User(
        id=uuid.uuid4(),
        email="operator@example.com",
        username="operator",
        hashed_password=get_password_hash("TestPass123!"),
        full_name="Operator User",
        role=UserRole.OPERATOR,
    )
    db_session.add(operator)
    await db_session.commit()

    response = await client.post(
        "/api/v1/auth/login",
        json={"email": operator.email, "password": "TestPass123!"},
    )
    return response.json()["access_token"]


@pytest.mark.asyncio
async def test_cable_type_crud(client: AsyncClient, admin_token: str) -> None:
    headers = {"Authorization": f"Bearer {admin_token}"}

    create_response = await client.post(
        "/api/v1/cable-types",
        headers=headers,
        json={
            "code": "TEST-001",
            "name": "Test Cable",
            "conductor_count": 3,
            "diameter_mm": "12.500",
            "insulation_type": "XLPE",
            "voltage_rating_kv": "1.00",
            "max_length_m": 1000,
        },
    )
    assert create_response.status_code == 201
    cable_id = create_response.json()["id"]

    list_response = await client.get("/api/v1/cable-types", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1

    get_response = await client.get(f"/api/v1/cable-types/{cable_id}", headers=headers)
    assert get_response.status_code == 200
    assert get_response.json()["code"] == "TEST-001"

    patch_response = await client.patch(
        f"/api/v1/cable-types/{cable_id}",
        headers=headers,
        json={"name": "Updated Cable"},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["name"] == "Updated Cable"

    delete_response = await client.delete(f"/api/v1/cable-types/{cable_id}", headers=headers)
    assert delete_response.status_code == 204


@pytest.mark.asyncio
async def test_operator_cannot_create_cable_type(client: AsyncClient, operator_token: str) -> None:
    response = await client.post(
        "/api/v1/cable-types",
        headers={"Authorization": f"Bearer {operator_token}"},
        json={
            "code": "OP-001",
            "name": "Operator Cable",
            "conductor_count": 1,
            "diameter_mm": "5.000",
            "insulation_type": "PVC",
            "voltage_rating_kv": "0.50",
        },
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_machine_and_production_order_crud(
    client: AsyncClient,
    admin_token: str,
    db_session: AsyncSession,
) -> None:
    headers = {"Authorization": f"Bearer {admin_token}"}

    cable = CableType(
        id=uuid.uuid4(),
        code="PO-CABLE",
        name="PO Cable",
        conductor_count=2,
        diameter_mm=Decimal("10.000"),
        insulation_type="PVC",
        voltage_rating_kv=Decimal("0.60"),
        max_length_m=1000,
    )
    db_session.add(cable)
    await db_session.commit()

    machine_response = await client.post(
        "/api/v1/machines",
        headers=headers,
        json={
            "code": "M-001",
            "name": "Test Extruder",
            "machine_type": "extruder",
            "location": "Hall A",
            "capacity_m_per_min": "10.00",
        },
    )
    assert machine_response.status_code == 201

    order_response = await client.post(
        "/api/v1/production-orders",
        headers=headers,
        json={
            "order_number": "PO-TEST-001",
            "cable_type_id": str(cable.id),
            "quantity_m": 500,
            "status": "draft",
            "priority": "normal",
        },
    )
    assert order_response.status_code == 201
    order_id = order_response.json()["id"]
    assert order_response.json()["cable_type"]["code"] == "PO-CABLE"

    list_response = await client.get("/api/v1/production-orders?status=draft", headers=headers)
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1

    patch_response = await client.patch(
        f"/api/v1/production-orders/{order_id}",
        headers=headers,
        json={"status": "scheduled"},
    )
    assert patch_response.status_code == 200
    assert patch_response.json()["status"] == "scheduled"


@pytest.mark.asyncio
async def test_unauthenticated_requests_are_rejected(client: AsyncClient) -> None:
    response = await client.get("/api/v1/cable-types")
    assert response.status_code == 401
