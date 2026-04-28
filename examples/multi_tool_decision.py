"""Multi-tool decision example.

Demonstrates MiMo doing real long-chain reasoning: planning, parallel tool
dispatch, mid-state evaluation, and synthesis. The default question requires
data from at least three independent public sources.

Usage:
    export MIMO_API_KEY=sk-...
    python examples/multi_tool_decision.py "Should I rotate stables into ETH staking right now?"
"""

from __future__ import annotations

import os
import sys

from mimo_agent_kit import MiMoClient, Orchestrator
from mimo_agent_kit.registry import default_registry
import mimo_agent_kit.tools  # noqa: F401


DECISION_SYSTEM_PROMPT = (
    "You are a crypto research analyst. For decision-style questions, you MUST: "
    "(1) identify the data dimensions needed, (2) call the relevant tools — in "
    "parallel when possible — to gather evidence, (3) re-plan if a tool result "
    "suggests another check is warranted, (4) produce a final answer with a "
    "tiered recommendation (e.g. strong yes / lean yes / neutral / lean no / "
    "strong no), the key evidence behind it, and the tool each fact came from. "
    "Never answer without calling tools first when fresh market data is required."
)


def main() -> None:
    api_key = os.environ.get("MIMO_API_KEY")
    if not api_key:
        sys.exit("MIMO_API_KEY env var is required")

    query = " ".join(sys.argv[1:]) or (
        "I'm holding USDC on Ethereum. Given current ETH perp funding, top "
        "stablecoin yields on Ethereum, and any active Polymarket events about "
        "ETH price, should I rotate into ETH staking now? Give a tiered call."
    )

    client = MiMoClient(
        api_key=api_key,
        model=os.environ.get("MIMO_MODEL", "mimo-pro"),
        base_url=os.environ.get("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1"),
    )
    orch = Orchestrator(
        client=client,
        registry=default_registry(),
        system_prompt=DECISION_SYSTEM_PROMPT,
        max_steps=8,
    )

    print(f"Query: {query}\n")
    result = orch.run(query, on_step=_print_step)
    print("\n=== FINAL ANSWER ===")
    print(result.answer)
    print(f"\n(stopped: {result.stopped_reason}, {result.elapsed_sec:.1f}s, {len(result.steps)} steps)")


def _print_step(step) -> None:
    if step.kind == "tool":
        name = step.data.get("name")
        args = step.data.get("args")
        err = step.data.get("error")
        if err:
            print(f"[step {step.n}] tool {name}({args}) -> ERROR: {err}")
        else:
            preview = step.data.get("result_preview", "")
            print(f"[step {step.n}] tool {name}({args}) -> {preview[:200]}...")
    else:
        print(f"[step {step.n}] {step.kind}")


if __name__ == "__main__":
    main()
