"""Conditional routing evaluation for workflow steps."""

from __future__ import annotations

from typing import Any


def _resolve_field(context: dict[str, Any], field: str) -> Any:
    if field in context:
        return context[field]
    if "." in field:
        current: Any = context
        for part in field.split("."):
            if not isinstance(current, dict) or part not in current:
                return None
            current = current[part]
        return current
    return None


def evaluate_condition(condition: dict[str, Any], context: dict[str, Any]) -> bool:
    field = condition.get("field")
    if not field:
        return False

    actual = _resolve_field(context, field)
    operator = condition.get("op", "eq")
    expected = condition.get("value")

    if operator == "eq":
        return actual == expected
    if operator == "ne":
        return actual != expected
    if operator == "gt":
        return actual is not None and expected is not None and actual > expected
    if operator == "gte":
        return actual is not None and expected is not None and actual >= expected
    if operator == "lt":
        return actual is not None and expected is not None and actual < expected
    if operator == "lte":
        return actual is not None and expected is not None and actual <= expected
    if operator == "in":
        return actual in (expected or [])
    if operator == "truthy":
        return bool(actual)
    if operator == "falsy":
        return not bool(actual)
    return False


def resolve_next_step_key(routing: dict[str, Any], context: dict[str, Any]) -> str | None:
    """Evaluate conditional routes and fall back to default_next."""
    routes = routing.get("routes") or routing.get("conditions") or []
    for route in routes:
        condition = route.get("condition") or route.get("if") or {}
        if evaluate_condition(condition, context):
            next_key = route.get("next") or route.get("next_step_key")
            if next_key:
                return str(next_key)

    default_next = routing.get("default_next")
    return str(default_next) if default_next else None
