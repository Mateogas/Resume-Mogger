"""App settings + config loaders.

Runtime knobs come from env (LLM provider, model, ollama url). Rubric and tiers are
loaded from YAML so calibration can retune scoring without touching code.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

CONFIG_DIR = Path(__file__).parent / "config"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CVMOG_", env_file=".env", extra="ignore")

    # LLM provider — "ollama" today; swap impl for a hosted API later (plan §Ollama).
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b-instruct"
    llm_timeout_s: float = 120.0

    # CORS origins for the Vite dev frontend.
    cors_origins: list[str] = ["http://localhost:5173"]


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
