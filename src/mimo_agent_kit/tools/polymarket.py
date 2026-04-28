"""Polymarket Gamma public API — search prediction markets. No key required."""

from __future__ import annotations

from typing import Any

import requests

from ..registry import tool


_GAMMA_EVENTS = "https://gamma-api.polymarket.com/events"
_TIMEOUT = 15.0


@tool(
    name="polymarket_search_events",
    description=(
        "Search active Polymarket prediction-market events by keyword. Returns "
        "event titles, resolution dates, and current outcome probabilities. "
        "Useful for gauging market-implied odds on news events, political "
        "outcomes, crypto price targets, etc."
    ),
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Keyword to search event titles."},
            "limit": {"type": "integer", "description": "Number of events to return. Default 5.", "minimum": 1, "maximum": 20},
            "active_only": {"type": "boolean", "description": "If true (default), exclude closed markets."},
        },
        "required": ["query"],
    },
)
def search_events(query: str, limit: int = 5, active_only: bool = True) -> dict[str, Any]:
    params: dict[str, Any] = {
        "limit": limit,
        "order": "volume",
        "ascending": False,
        "active": "true" if active_only else "false",
        "closed": "false" if active_only else "true",
    }
    resp = requests.get(_GAMMA_EVENTS, params=params, timeout=_TIMEOUT)
    resp.raise_for_status()
    events = resp.json() or []

    q = query.lower()
    matched = [e for e in events if q in (e.get("title") or "").lower() or q in (e.get("description") or "").lower()]
    if not matched:
        # Fall back to a server-side search query if available.
        resp = requests.get(_GAMMA_EVENTS, params={**params, "search": query}, timeout=_TIMEOUT)
        if resp.status_code == 200:
            matched = resp.json() or []

    out = []
    for e in matched[:limit]:
        markets = e.get("markets") or []
        outcomes = []
        for m in markets[:5]:
            outcomes.append(
                {
                    "question": m.get("question"),
                    "yes_price": _safe_float(m.get("lastTradePrice")),
                    "volume_usd": _safe_float(m.get("volumeNum")),
                    "end_date": m.get("endDate"),
                }
            )
        out.append(
            {
                "title": e.get("title"),
                "slug": e.get("slug"),
                "volume_usd": _safe_float(e.get("volume")),
                "end_date": e.get("endDate"),
                "outcomes": outcomes,
            }
        )
    return {"query": query, "count": len(out), "events": out}


def _safe_float(v: Any) -> float | None:
    try:
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None
