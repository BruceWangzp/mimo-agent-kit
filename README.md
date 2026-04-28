# mimo-agent-kit

A minimal Python framework for building **MiMo-orchestrated multi-tool agents**, with a focus on the crypto / on-chain domain.

It gives you three things:

1. A **decorator-based tool registry** that auto-generates OpenAI-compatible tool schemas from plain Python functions.
2. A **MiMo tool-calling orchestrator** — a small ReAct-style loop that does planning → parallel tool dispatch → mid-state re-planning → synthesis, while preserving MiMo V2.5's `reasoning_content` across turns.
3. Three **ready-to-run demo tools** that hit only fully-public APIs (DefiLlama, Polymarket Gamma, Binance public futures) so you can run end-to-end agents without any third-party API keys beyond MiMo itself.

> 🚀 **Production reference:** this kit is the open-source distillation of the framework that powers [MyCryptoX](https://mycrypto.vimfuture.cc) — a live MiMo-driven crypto research assistant. The production deployment runs ~50+ tools across social, on-chain, CEX, and prediction-market data; this repo ships the plumbing plus 3 illustrative tools so you can build your own.

---

## Why MiMo?

We picked MiMo as the orchestration model after running it side-by-side with several alternatives in production. The properties that mattered:

- **Stable tool-calling**: MiMo's `tool_calls` adherence is reliable enough to chain 5–10 calls without prompt-engineering acrobatics.
- **Long context**: holds the full conversation + accumulated tool outputs without truncation surprises.
- **Reasoning depth**: handles "decision-style" questions that require gathering 3–5 independent signals and weighing them, not just question-answering.
- **Cost shape**: the price-per-quality ratio at production volume is the best in its class for our workload.

This kit is opinionated around MiMo's API surface — including preserving `reasoning_content` between turns, which V2.5 expects.

---

## Install

```bash
pip install -e .
# or, if you just want to run the examples:
pip install requests
```

Requires Python 3.10+.

## Quickstart

```python
from mimo_agent_kit import MiMoClient, Orchestrator
from mimo_agent_kit.registry import default_registry
import mimo_agent_kit.tools  # registers demo tools

client = MiMoClient(api_key="sk-...", model="mimo-v2.5")
orch = Orchestrator(client=client, registry=default_registry())

result = orch.run("What's the highest stablecoin yield on Ethereum right now?")
print(result.answer)
```

Or run the bundled examples:

```bash
export MIMO_API_KEY=sk-...

# Single-tool: simple lookup
python examples/single_tool.py "What's the BTC perp funding rate right now?"

# Multi-tool: real long-chain reasoning across 3+ data sources
python examples/multi_tool_decision.py
```

---

## Adding your own tool

Tools are just Python functions with a decorator that captures their JSON schema:

```python
from mimo_agent_kit.registry import tool
import requests

@tool(
    name="coingecko_price",
    description="Get the current USD price of a coin by CoinGecko ID.",
    parameters={
        "type": "object",
        "properties": {
            "coin_id": {"type": "string", "description": "CoinGecko coin ID, e.g. 'bitcoin'."},
        },
        "required": ["coin_id"],
    },
)
def coingecko_price(coin_id: str) -> dict:
    r = requests.get(
        "https://api.coingecko.com/api/v3/simple/price",
        params={"ids": coin_id, "vs_currencies": "usd"},
        timeout=10,
    )
    r.raise_for_status()
    return r.json()
```

Import the module before constructing the orchestrator and the tool is automatically advertised to MiMo.

---

## Architecture

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the orchestrator loop diagram and an end-to-end trace of a real multi-tool decision query.

In short:

```
                ┌────────────────────────────────┐
   user query ─►│   MiMo (planning + synthesis)  │◄──┐
                └──────────────┬─────────────────┘   │
                               │ tool_calls          │
                ┌──────────────▼─────────────────┐   │
                │  Registry.dispatch (parallel)  │   │ tool results
                └──────────────┬─────────────────┘   │
                               │                     │
              ┌────────────┬───┴────┬─────────────┐  │
              ▼            ▼        ▼             ▼  │
           DefiLlama   Polymarket  Binance     ...your tools
              │            │        │             │  │
              └────────────┴────┬───┴─────────────┘  │
                                └────────────────────┘
                                  loop until final
```

---

## What's intentionally out of scope

- **Streaming responses** — single-shot only; add it yourself if you need it.
- **Auth / rate limiting / quotas** — this is a kit, not a service.
- **A web UI** — bring your own (the production deployment uses a separate web frontend that's not part of this kit).
- **Private data integrations** — the demo tools use only fully-public endpoints. Integrating paid data providers (Twitter, KOL feeds, on-chain providers) is straightforward but intentionally left to the user.

---

## License

MIT — see [LICENSE](LICENSE).
