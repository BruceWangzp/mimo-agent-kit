"""Minimal example: ask MiMo a question that needs exactly one tool call.

Usage:
    export MIMO_API_KEY=sk-...
    python examples/single_tool.py "What's the current funding rate for BTC perps?"
"""

from __future__ import annotations

import os
import sys

from mimo_agent_kit import MiMoClient, Orchestrator
from mimo_agent_kit.registry import default_registry
import mimo_agent_kit.tools  # noqa: F401  (registers demo tools)


def main() -> None:
    api_key = os.environ.get("MIMO_API_KEY")
    if not api_key:
        sys.exit("MIMO_API_KEY env var is required")

    query = " ".join(sys.argv[1:]) or "What's the current funding rate for BTC perps?"

    client = MiMoClient(
        api_key=api_key,
        model=os.environ.get("MIMO_MODEL", "mimo-v2.5"),
        base_url=os.environ.get("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1"),
    )
    orch = Orchestrator(client=client, registry=default_registry(), max_steps=4)

    result = orch.run(query, on_step=lambda s: print(f"[step {s.n} {s.kind}] {s.data}"))
    print("\n=== ANSWER ===")
    print(result.answer)
    print(f"\n(stopped: {result.stopped_reason}, {result.elapsed_sec:.1f}s, {len(result.steps)} steps)")


if __name__ == "__main__":
    main()
