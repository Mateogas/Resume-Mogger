"""App settings + config loaders.

Runtime knobs come from env (LLM provider, model, ollama url). Rubric and tiers are
loaded from YAML so calibration can retune scoring without touching code.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Any

import yaml
from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

CONFIG_DIR = Path(__file__).parent / "config"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CVMOG_", env_file=".env", extra="ignore")

    # LLM provider — "ollama" (local) or "openai_compatible" (Groq/xAI/Together/etc).
    llm_provider: str = "ollama"
    llm_timeout_s: float = 120.0

    # Ollama (local) settings.
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b-instruct"

    # OpenAI-compatible hosted provider settings (defaults target Groq).
    api_key: str = ""
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"

    # Outbound: back off on provider 429s (retry-after aware).
    llm_max_retries: int = 3
    llm_max_backoff_s: float = 30.0

    # Inbound rate limits (protect our backend from spam). 0 disables a limit.
    # NOTE: the *real* provider ceiling is token-based (Groq free tier: 12K TPM /
    # 100K TPD, ~1 resume/min since one score ≈ 10K tokens across 2 calls). We can't
    # model tokens from request counts, so these stay conservative and the outbound
    # 429 + retry-after backoff (llm_client) is the true guardrail against the quota.
    rate_limit_per_ip_per_min: int = 3
    rate_limit_global_per_min: int = 6

    # Reject oversized uploads before reading them into memory.
    max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB

    # CORS origins. Comma-separated in env, e.g.
    # CVMOG_CORS_ORIGINS="http://localhost:5173,https://cv-mogger.vercel.app"
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_csv(cls, v):
        if isinstance(v, str):
            return [o.strip() for o in v.split(",") if o.strip()]
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def load_rubric() -> dict[str, Any]:
    with open(CONFIG_DIR / "rubric.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


@lru_cache
def load_tiers() -> list[dict[str, Any]]:
    with open(CONFIG_DIR / "tiers.yaml", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["tiers"]
