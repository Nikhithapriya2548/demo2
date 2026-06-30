"""Authentication endpoint tests."""

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.security import get_password_hash
from app.database import get_db
from app.main import app
from app.models.enums import UserRole
from app.models.user import User

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def db_session():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with engine.begin() as conn:
        await conn.run_sync(lambda sync_conn: User.__table__.create(sync_conn, checkfirst=True))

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


async def create_user(
    session: AsyncSession,
    *,
    email: str,
    username: str,
    role: UserRole = UserRole.OPERATOR,
) -> User:
    user = User(
        id=uuid.uuid4(),
        email=email,
        username=username,
        hashed_password=get_password_hash("TestPass123!"),
        full_name="Test User",
        role=role,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


@pytest.mark.asyncio
async def test_register_and_login(client: AsyncClient) -> None:
    register_response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@example.com",
            "username": "newuser",
            "password": "TestPass123!",
            "full_name": "New User",
        },
    )
    assert register_response.status_code == 201
    body = register_response.json()
    assert body["email"] == "newuser@example.com"
    assert body["role"] == "operator"

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "newuser@example.com", "password": "TestPass123!"},
    )
    assert login_response.status_code == 200
    tokens = login_response.json()
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_me_requires_authentication(client: AsyncClient, db_session: AsyncSession) -> None:
    user = await create_user(
        db_session,
        email="me@example.com",
        username="meuser",
    )

    unauthorized = await client.get("/api/v1/auth/me")
    assert unauthorized.status_code == 401

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "TestPass123!"},
    )
    token = login_response.json()["access_token"]

    me_response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["email"] == user.email


@pytest.mark.asyncio
async def test_admin_only_user_list(client: AsyncClient, db_session: AsyncSession) -> None:
    admin = await create_user(
        db_session,
        email="admin@example.com",
        username="adminuser",
        role=UserRole.ADMIN,
    )
    operator = await create_user(
        db_session,
        email="operator@example.com",
        username="operatoruser",
        role=UserRole.OPERATOR,
    )

    operator_login = await client.post(
        "/api/v1/auth/login",
        json={"email": operator.email, "password": "TestPass123!"},
    )
    operator_token = operator_login.json()["access_token"]

    forbidden = await client.get(
        "/api/v1/auth/users",
        headers={"Authorization": f"Bearer {operator_token}"},
    )
    assert forbidden.status_code == 403

    admin_login = await client.post(
        "/api/v1/auth/login",
        json={"email": admin.email, "password": "TestPass123!"},
    )
    admin_token = admin_login.json()["access_token"]

    allowed = await client.get(
        "/api/v1/auth/users",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert allowed.status_code == 200
    assert len(allowed.json()) >= 2


@pytest.mark.asyncio
async def test_refresh_token(client: AsyncClient, db_session: AsyncSession) -> None:
    user = await create_user(
        db_session,
        email="refresh@example.com",
        username="refreshuser",
    )

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": user.email, "password": "TestPass123!"},
    )
    refresh_token = login_response.json()["refresh_token"]

    refresh_response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert refresh_response.status_code == 200
    assert refresh_response.json()["access_token"]
