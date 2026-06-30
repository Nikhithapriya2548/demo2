"""Database model and relationship tests."""

import pytest
from sqlalchemy import inspect

import app.models  # noqa: F401
from app.database import Base


@pytest.mark.asyncio
async def test_all_tables_registered() -> None:
    expected = {
        "users",
        "cable_types",
        "machines",
        "production_orders",
        "workflow_steps",
        "machine_logs",
        "simulation_logs",
        "reports",
        "alarms",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))


def test_production_order_relationships() -> None:
    mapper = inspect(Base.metadata.tables["production_orders"])
    fk_targets = {fk.target_fullname for fk in mapper.foreign_keys}
    assert "cable_types.id" in fk_targets
    assert "users.id" in fk_targets


def test_workflow_step_unique_constraint() -> None:
    table = Base.metadata.tables["workflow_steps"]
    constraint_names = {c.name for c in table.constraints if hasattr(c, "name") and c.name}
    assert "uq_order_step_sequence" in constraint_names
