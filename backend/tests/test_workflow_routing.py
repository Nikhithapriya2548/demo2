"""Workflow routing unit tests."""

from app.services.workflow.routing import evaluate_condition, resolve_next_step_key


def test_resolve_next_step_uses_matching_route() -> None:
    routing = {
        "routes": [
            {"condition": {"field": "quality_passed", "op": "eq", "value": True}, "next": "completion"},
            {"condition": {"field": "quality_passed", "op": "eq", "value": False}, "next": "rework"},
        ],
        "default_next": "scrap",
    }
    assert resolve_next_step_key(routing, {"quality_passed": True}) == "completion"
    assert resolve_next_step_key(routing, {"quality_passed": False}) == "rework"


def test_resolve_next_step_falls_back_to_default() -> None:
    routing = {
        "routes": [
            {"condition": {"field": "requires_armoring", "op": "eq", "value": True}, "next": "armoring"},
        ],
        "default_next": "testing",
    }
    assert resolve_next_step_key(routing, {"requires_armoring": False}) == "testing"


def test_evaluate_condition_supports_nested_fields() -> None:
    context = {"last_inspection": {"passed": True}}
    assert evaluate_condition({"field": "last_inspection.passed", "op": "truthy"}, context) is True


def test_evaluate_condition_numeric_comparison() -> None:
    assert evaluate_condition({"field": "diameter_mm", "op": "lte", "value": 26.0}, {"diameter_mm": 25.4}) is True
