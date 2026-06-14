"""Swappable LLM interface (plan §Ollama — load-bearing).

`LLMClient` is the only thing the parser/judge depend on. `OllamaClient` is the local
impl. To go hosted later, add another impl (e.g. AnthropicClient) and flip the provider
in settings — no change to scoring/parsing code.
"""
from __future__ import annotations

import json
from typing import Protocol

import httpx

from ..settings import Settings, get_settings


class LLMClient(Protocol):
    def complete_json(self, system: str, prompt: str) -> dict:
        """Return parsed JSON from the model. Raises on transport/JSON failure."""
        ...


class OllamaClient:
    """Talks to a local Ollama server. Forces JSON output, temperature 0."""

    def __init__(self, settings: Settings | None = None):
        self._s = settings or get_settings()

    def complete_json(self, system: str, prompt: str) -> dict:
        payload = {
            "model": self._s.ollama_model,
            "format": "json",
            "stream": False,
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        with httpx.Client(timeout=self._s.llm_timeout_s) as client:
            resp = client.post(f"{self._s.ollama_base_url}/api/chat", json=payload)
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
        return json.loads(content)


def get_llm_client(settings: Settings | None = None) -> LLMClient:
    s = settings or get_settings()
    if s.llm_provider == "ollama":
        return OllamaClient(s)
    raise ValueError(f"Unknown llm_provider: {s.llm_provider}")
