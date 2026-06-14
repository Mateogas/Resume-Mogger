"""Swappable LLM interface (plan §Ollama — load-bearing).

`LLMClient` is the only thing the parser/judge depend on. `OllamaClient` is the local
impl. To go hosted later, add another impl (e.g. AnthropicClient) and flip the provider
in settings — no change to scoring/parsing code.
"""
from __future__ import annotations

import json
import time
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


class OpenAICompatibleClient:
    """Any OpenAI-compatible chat API (Groq, xAI Grok, Together, OpenRouter, OpenAI).

    Configured via settings: api_key, llm_base_url, llm_model. Forces JSON mode +
    temperature 0. (JSON mode requires the word "json" somewhere in the messages — our
    parser/judge system prompts already include it.)
    """

    def __init__(self, settings: Settings | None = None):
        self._s = settings or get_settings()
        if not self._s.api_key:
            raise ValueError("api_key not set (CVMOG_API_KEY) for openai_compatible provider")

    def complete_json(self, system: str, prompt: str) -> dict:
        payload = {
            "model": self._s.llm_model,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }
        headers = {"Authorization": f"Bearer {self._s.api_key}"}
        url = f"{self._s.llm_base_url}/chat/completions"

        with httpx.Client(timeout=self._s.llm_timeout_s) as client:
            # Respect provider 429s: back off using the retry-after header (plan: outbound limits).
            for attempt in range(self._s.llm_max_retries + 1):
                resp = client.post(url, json=payload, headers=headers)
                if resp.status_code == 429 and attempt < self._s.llm_max_retries:
                    wait = float(resp.headers.get("retry-after", 2 ** attempt))
                    time.sleep(min(wait, self._s.llm_max_backoff_s))
                    continue
                resp.raise_for_status()
                content = resp.json()["choices"][0]["message"]["content"]
                return json.loads(content)
        raise RuntimeError("exhausted retries against LLM provider")


def get_llm_client(settings: Settings | None = None) -> LLMClient:
    s = settings or get_settings()
    if s.llm_provider == "ollama":
        return OllamaClient(s)
    if s.llm_provider == "openai_compatible":
        return OpenAICompatibleClient(s)
    raise ValueError(f"Unknown llm_provider: {s.llm_provider}")
