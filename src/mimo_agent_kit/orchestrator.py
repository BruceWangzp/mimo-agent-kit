"""MiMo tool-calling orchestrator.

A small ReAct-style loop:
  1. Send user message + tool schemas to MiMo.
  2. If MiMo returns tool_calls, dispatch them via the Registry, append the
     results as `tool` messages, and loop.
  3. Stop when MiMo returns a plain assistant message or `max_steps` is hit.

MiMo V2.5 returns `reasoning_content` alongside `content`; we preserve it on
assistant messages so subsequent turns retain the chain of thought.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from .client import MiMoClient
from .registry import Registry


StepCallback = Callable[["Step"], None]


DEFAULT_SYSTEM_PROMPT = (
    "You are an analyst agent. You have access to a set of tools. "
    "When a user asks a question, decide which tools to call, in what order, "
    "and synthesize their outputs into a clear, sourced answer. Prefer "
    "calling multiple tools in parallel when their inputs do not depend on "
    "each other. Always cite the tool you got each fact from."
)


@dataclass
class Step:
    n: int
    kind: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class RunResult:
    query: str
    answer: str
    steps: list[Step]
    stopped_reason: str
    elapsed_sec: float


@dataclass
class Orchestrator:
    client: MiMoClient
    registry: Registry
    system_prompt: str = DEFAULT_SYSTEM_PROMPT
    max_steps: int = 8
    temperature: float = 0.3

    def run(self, query: str, *, on_step: StepCallback | None = None) -> RunResult:
        started = time.time()
        steps: list[Step] = []
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": query},
        ]
        tools = self.registry.schemas()
        stopped = "max_steps"

        for n in range(1, self.max_steps + 1):
            response = self.client.chat(
                messages,
                tools=tools,
                temperature=self.temperature,
            )
            choice = response["choices"][0]
            msg = choice["message"]

            assistant_msg: dict[str, Any] = {
                "role": "assistant",
                "content": msg.get("content") or "",
            }
            if msg.get("reasoning_content"):
                assistant_msg["reasoning_content"] = msg["reasoning_content"]
            if msg.get("tool_calls"):
                assistant_msg["tool_calls"] = msg["tool_calls"]
            messages.append(assistant_msg)

            tool_calls = msg.get("tool_calls") or []
            if not tool_calls:
                step = Step(n=n, kind="final", data={"answer": msg.get("content", "")})
                steps.append(step)
                if on_step:
                    on_step(step)
                stopped = "final_answer"
                break

            for call in tool_calls:
                fn_name = call["function"]["name"]
                raw_args = call["function"].get("arguments") or "{}"
                try:
                    args = json.loads(raw_args)
                except json.JSONDecodeError:
                    args = {}

                try:
                    result = self.registry.call(fn_name, args)
                    result_payload = json.dumps(result, ensure_ascii=False, default=str)
                    err = None
                except Exception as exc:  # noqa: BLE001 — surface tool errors to LLM
                    result_payload = json.dumps({"error": str(exc)})
                    err = str(exc)

                step = Step(
                    n=n,
                    kind="tool",
                    data={"name": fn_name, "args": args, "result_preview": result_payload[:500], "error": err},
                )
                steps.append(step)
                if on_step:
                    on_step(step)

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call["id"],
                        "content": result_payload,
                    }
                )
        else:
            # max_steps hit without final answer; ask MiMo for a synthesis pass.
            messages.append(
                {
                    "role": "user",
                    "content": "Step budget reached. Synthesize a final answer from the tool results above.",
                }
            )
            response = self.client.chat(messages, temperature=self.temperature)
            final = response["choices"][0]["message"].get("content", "")
            steps.append(Step(n=self.max_steps + 1, kind="final", data={"answer": final}))

        return RunResult(
            query=query,
            answer=steps[-1].data.get("answer", "") if steps else "",
            steps=steps,
            stopped_reason=stopped,
            elapsed_sec=time.time() - started,
        )
