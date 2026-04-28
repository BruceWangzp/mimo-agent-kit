"""Thin MiMo client.

MiMo exposes an OpenAI-compatible `/v1/chat/completions` endpoint. This module
keeps the surface area tiny: one method, `chat`, that posts the request and
returns the parsed JSON response. Streaming, batch, and embeddings are out of
scope for this kit — the orchestrator only needs single-shot chat with tools.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class MiMoClient:
    api_key: str
    model: str
    base_url: str = "https://api.xiaomimimo.com/v1"
    timeout: float = 60.0

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.3,
        extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
        }
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        if extra:
            payload.update(extra)

        resp = requests.post(
            f"{self.base_url.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()
