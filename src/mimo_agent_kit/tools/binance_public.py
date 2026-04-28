"""Binance public market-data endpoints — funding rate, open interest, 24h ticker.

Uses the futures (USDT-M) public API. No key required.
"""

from __future__ import annotations

from typing import Any

import requests

from ..registry import tool


_FAPI = "https://fapi.binance.com/fapi/v1"
_TIMEOUT = 10.0


def _normalize_symbol(symbol: str) -> str:
    s = symbol.upper().replace("-", "").replace("/", "")
    if not s.endswith("USDT") and not s.endswith("USDC"):
        s = f"{s}USDT"
    return s


@tool(
    name="binance_perp_metrics",
    description=(
        "Fetch perpetual-futures health metrics for a token from Binance: "
        "current mark price, funding rate, open interest, and 24h price change. "
        "Use this to assess whether a token is being aggressively long/short on perps."
    ),
    parameters={
        "type": "object",
        "properties": {
            "symbol": {
                "type": "string",
                "description": "Token symbol, e.g. 'BTC' or 'ETH'. USDT pair is assumed.",
            },
        },
        "required": ["symbol"],
    },
)
def perp_metrics(symbol: str) -> dict[str, Any]:
    sym = _normalize_symbol(symbol)

    premium = requests.get(f"{_FAPI}/premiumIndex", params={"symbol": sym}, timeout=_TIMEOUT)
    premium.raise_for_status()
    p = premium.json()

    oi = requests.get(f"{_FAPI}/openInterest", params={"symbol": sym}, timeout=_TIMEOUT)
    oi.raise_for_status()
    o = oi.json()

    ticker = requests.get(f"{_FAPI}/ticker/24hr", params={"symbol": sym}, timeout=_TIMEOUT)
    ticker.raise_for_status()
    t = ticker.json()

    return {
        "symbol": sym,
        "mark_price": _f(p.get("markPrice")),
        "index_price": _f(p.get("indexPrice")),
        "funding_rate": _f(p.get("lastFundingRate")),
        "next_funding_time_ms": p.get("nextFundingTime"),
        "open_interest_base": _f(o.get("openInterest")),
        "price_change_pct_24h": _f(t.get("priceChangePercent")),
        "volume_quote_24h": _f(t.get("quoteVolume")),
        "high_24h": _f(t.get("highPrice")),
        "low_24h": _f(t.get("lowPrice")),
    }


def _f(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None
