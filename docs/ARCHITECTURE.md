# Architecture

## The orchestrator loop

The core of the kit is `Orchestrator.run(query)`. It is a small, explicit ReAct-style loop. There are no hidden agent abstractions and no multi-agent class hierarchies — MiMo itself is the planner; the registry is just a function table.

```
START
  │
  │  messages = [system_prompt, user_query]
  │  tools    = registry.schemas()
  │
  ▼
┌──────────────────────────────────────────────┐
│ for n in 1..max_steps:                       │
│                                              │
│   response = MiMo.chat(messages, tools)      │
│   msg      = response.choices[0].message     │
│                                              │
│   append assistant msg (with reasoning_      │
│     content + tool_calls if present)         │
│                                              │
│   if no tool_calls in msg:                   │
│       return msg.content as final answer ◄── STOP
│                                              │
│   for each tool_call in msg.tool_calls:      │
│       result = registry.call(name, args)     │
│       append tool result message             │
│                                              │
└──────────────────────────────────────────────┘
  │
  ▼
if max_steps hit → ask MiMo for a synthesis pass with no tools.
```

### Why this shape

- **MiMo is the planner.** We don't pre-script which tools fire in what order. MiMo decides — and can issue *multiple* tool calls in one turn for parallel dispatch when their inputs are independent.
- **Mid-state re-planning is free.** Because tool results are fed back as `tool` messages and the loop continues, MiMo can issue a follow-up call based on what it just learned ("the funding rate spiked → also pull open interest").
- **`reasoning_content` survives.** MiMo V2.5 uses `reasoning_content` in addition to `content`. We propagate it on assistant messages so the chain of thought is available on subsequent turns. Without this, V2.5 loses coherence on multi-step decisions.
- **Tool errors don't crash the loop.** If a tool raises, the exception is JSON-encoded as the tool result. MiMo gets to see the error and either retry, fall back, or note the gap in its final answer.

## A real multi-tool decision trace

The example `examples/multi_tool_decision.py` runs a query like:

> "I'm holding USDC on Ethereum. Given current ETH perp funding, top stablecoin yields on Ethereum, and any active Polymarket events about ETH price, should I rotate into ETH staking now? Give a tiered call."

A typical trace looks like (preview output):

```
[step 1] tool binance_perp_metrics({'symbol': 'ETH'})
       -> {"symbol":"ETHUSDT","funding_rate":0.000087,"open_interest_base":...}
[step 1] tool defillama_top_yields({'chain':'Ethereum','stablecoin_only':True,'limit':5})
       -> {"pools":[{"project":"...","apy_pct":12.4,...}, ...]}
[step 1] tool polymarket_search_events({'query':'ETH price','limit':5})
       -> {"events":[{"title":"...","outcomes":[{"yes_price":0.42,...}]}]}
[step 2] final
=== FINAL ANSWER ===
LEAN NO. Rationale:
  - ETH perp funding is mildly positive (long-skewed) → no contrarian signal.
  - Top USDC pool on Ethereum is currently paying 12.4% APY (Aave v3) vs.
    ETH staking ~3.5% — yield gap favors staying in stables.
  - Polymarket implies ~42% probability of ETH > $X by month-end → no
    strong directional edge.
  Sources: binance_perp_metrics, defillama_top_yields, polymarket_search_events.
```

Note that:
- MiMo issued **three tool calls in one turn** (parallel dispatch).
- It produced a **tiered call** (LEAN NO) with **per-fact source attribution**.
- The whole interaction is one `Orchestrator.run()` call from the user's POV.

## Extending in production

The production deployment behind [mycrypto.vimfuture.cc](https://mycrypto.vimfuture.cc) extends this base in three directions:

1. **More tools** (~50+): paid Twitter feeds, KOL sentiment, on-chain whale tracking, CEX OHLCV, project-specific knowledge bases.
2. **Cost/usage observability**: per-tool cost attribution surfaced into the chat UI so users can see "this answer cost ¥0.07: MiMo ¥0.03 + 4 tool calls ¥0.04."
3. **Backup model link**: a DeepSeek V4 fallback used only for offline regression testing of MiMo output quality — production always answers from MiMo.

The kit intentionally ships only #1's plumbing (registry + 3 demo tools). Items #2 and #3 are application-layer concerns.
