"""Decorator-based tool registry.

Tools are plain Python functions decorated with @tool(...). The decorator
captures an OpenAI-compatible JSON schema so the orchestrator can advertise
the tool to MiMo without any boilerplate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


ToolHandler = Callable[..., Any]


@dataclass
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    handler: ToolHandler

    def to_openai_schema(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


@dataclass
class Registry:
    specs: dict[str, ToolSpec] = field(default_factory=dict)

    def register(self, spec: ToolSpec) -> None:
        if spec.name in self.specs:
            raise ValueError(f"tool already registered: {spec.name}")
        self.specs[spec.name] = spec

    def schemas(self) -> list[dict[str, Any]]:
        return [s.to_openai_schema() for s in self.specs.values()]

    def call(self, name: str, arguments: dict[str, Any]) -> Any:
        if name not in self.specs:
            raise KeyError(f"unknown tool: {name}")
        return self.specs[name].handler(**arguments)

    def merge(self, other: "Registry") -> "Registry":
        merged = Registry()
        for s in self.specs.values():
            merged.register(s)
        for s in other.specs.values():
            merged.register(s)
        return merged


_DEFAULT_REGISTRY = Registry()


def tool(
    *,
    name: str,
    description: str,
    parameters: dict[str, Any],
    registry: Registry | None = None,
) -> Callable[[ToolHandler], ToolHandler]:
    """Register a function as a MiMo-callable tool.

    `parameters` is the JSON schema for the function's arguments
    (OpenAI tool-calling format).
    """

    target = registry if registry is not None else _DEFAULT_REGISTRY

    def decorator(fn: ToolHandler) -> ToolHandler:
        target.register(
            ToolSpec(
                name=name,
                description=description,
                parameters=parameters,
                handler=fn,
            )
        )
        return fn

    return decorator


def default_registry() -> Registry:
    return _DEFAULT_REGISTRY
