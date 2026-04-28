"""Registry tests — no network, no MiMo key required."""

from __future__ import annotations

import pytest

from mimo_agent_kit.registry import Registry, tool


def test_register_and_call() -> None:
    reg = Registry()

    @tool(
        name="add",
        description="Add two ints.",
        parameters={
            "type": "object",
            "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
            "required": ["a", "b"],
        },
        registry=reg,
    )
    def add(a: int, b: int) -> int:
        return a + b

    assert reg.call("add", {"a": 2, "b": 3}) == 5


def test_schemas_are_openai_shaped() -> None:
    reg = Registry()

    @tool(
        name="noop",
        description="No-op.",
        parameters={"type": "object", "properties": {}, "required": []},
        registry=reg,
    )
    def noop() -> dict:
        return {}

    schemas = reg.schemas()
    assert len(schemas) == 1
    assert schemas[0]["type"] == "function"
    assert schemas[0]["function"]["name"] == "noop"
    assert "parameters" in schemas[0]["function"]


def test_duplicate_registration_raises() -> None:
    reg = Registry()
    spec_args = dict(
        name="dup",
        description="d",
        parameters={"type": "object", "properties": {}, "required": []},
        registry=reg,
    )

    @tool(**spec_args)
    def first() -> None: ...

    with pytest.raises(ValueError):

        @tool(**spec_args)
        def second() -> None: ...


def test_unknown_tool_raises() -> None:
    reg = Registry()
    with pytest.raises(KeyError):
        reg.call("nope", {})
