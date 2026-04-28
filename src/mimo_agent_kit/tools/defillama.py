"""DefiLlama public API — TVL and yield-pool ranking. No key required."""

from __future__ import annotations

from typing import Any

import requests

from ..registry import tool


_PROTOCOLS = "https://api.llama.fi/protocols"
_YIELDS = "https://yields.llama.fi/pools"
_TIMEOUT = 15.0


@tool(
    name="defillama_top_protocols",
    description=(
        "Return the top DeFi protocols by total value locked (TVL), optionally "
        "filtered to a single chain. Use this to gauge which protocols dominate "
        "a chain or to look up a protocol's TVL trend."
    ),
    parameters={
        "type": "object",
        "properties": {
            "chain": {
                "type": "string",
                "description": "Chain name to filter by (e.g. 'Ethereum', 'Solana'). Omit for all chains.",
            },
            "limit": {
                "type": "integer",
                "description": "Number of protocols to return. Default 10.",
                "minimum": 1,
                "maximum": 50,
            },
        },
        "required": [],
    },
)
def top_protocols(chain: str | None = None, limit: int = 10) -> dict[str, Any]:
    resp = requests.get(_PROTOCOLS, timeout=_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()

    if chain:
        chain_l = chain.lower()
        data = [
            p for p in data
            if chain_l in [c.lower() for c in (p.get("chains") or [])]
        ]

    data.sort(key=lambda p: p.get("tvl") or 0, reverse=True)
    top = data[:limit]
    return {
        "chain_filter": chain,
        "count": len(top),
        "protocols": [
            {
                "name": p.get("name"),
                "category": p.get("category"),
                "tvl_usd": p.get("tvl"),
                "change_1d_pct": p.get("change_1d"),
                "change_7d_pct": p.get("change_7d"),
                "chains": p.get("chains"),
            }
            for p in top
        ],
    }


@tool(
    name="defillama_top_yields",
    description=(
        "Return the highest-APY DeFi yield pools, optionally filtered by chain "
        "or stablecoin-only. Use this to find where a user could park capital."
    ),
    parameters={
        "type": "object",
        "properties": {
            "chain": {"type": "string", "description": "Chain name filter, e.g. 'Ethereum'."},
            "stablecoin_only": {"type": "boolean", "description": "If true, only stablecoin pools."},
            "min_tvl_usd": {"type": "number", "description": "Minimum pool TVL in USD. Default 1_000_000."},
            "limit": {"type": "integer", "description": "Number of pools. Default 10.", "minimum": 1, "maximum": 50},
        },
        "required": [],
    },
)
def top_yields(
    chain: str | None = None,
    stablecoin_only: bool = False,
    min_tvl_usd: float = 1_000_000,
    limit: int = 10,
) -> dict[str, Any]:
    resp = requests.get(_YIELDS, timeout=_TIMEOUT)
    resp.raise_for_status()
    pools = resp.json().get("data", [])

    def keep(p: dict[str, Any]) -> bool:
        if (p.get("tvlUsd") or 0) < min_tvl_usd:
            return False
        if chain and (p.get("chain") or "").lower() != chain.lower():
            return False
        if stablecoin_only and not p.get("stablecoin"):
            return False
        return True

    pools = [p for p in pools if keep(p)]
    pools.sort(key=lambda p: p.get("apy") or 0, reverse=True)
    top = pools[:limit]
    return {
        "filters": {"chain": chain, "stablecoin_only": stablecoin_only, "min_tvl_usd": min_tvl_usd},
        "count": len(top),
        "pools": [
            {
                "project": p.get("project"),
                "symbol": p.get("symbol"),
                "chain": p.get("chain"),
                "apy_pct": p.get("apy"),
                "tvl_usd": p.get("tvlUsd"),
                "stablecoin": p.get("stablecoin"),
            }
            for p in top
        ],
    }
