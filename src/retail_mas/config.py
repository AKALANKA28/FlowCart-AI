"""Runtime configuration for local Ollama models and file paths."""

from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dotenv is optional in minimal tests
    def load_dotenv() -> None:
        return None


@dataclass(frozen=True)
class AppConfig:
    """Application configuration loaded from environment variables.

    No paid API keys are used. All model names point to local Ollama models.
    """

    coordinator_model: str = "gemma2:2b"
    analyst_model: str = "qwen2.5:7b"
    risk_model: str = "llama3.1:8b"
    report_model: str = "mistral:7b"
    ollama_base_url: str = "http://localhost:11434"
    temperature: float = 0.1
    allow_llm_fallback: bool = False
    trace_log_path: str = "logs/agent_trace.jsonl"


def _as_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def get_config() -> AppConfig:
    """Load application configuration from `.env` and process environment."""

    load_dotenv()
    return AppConfig(
        coordinator_model=os.getenv("COORDINATOR_MODEL", "gemma2:2b"),
        analyst_model=os.getenv("ANALYST_MODEL", "qwen2.5:7b"),
        risk_model=os.getenv("RISK_MODEL", "llama3.1:8b"),
        report_model=os.getenv("REPORT_MODEL", "mistral:7b"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        temperature=float(os.getenv("OLLAMA_TEMPERATURE", "0.1")),
        allow_llm_fallback=_as_bool(os.getenv("ALLOW_LLM_FALLBACK"), False),
        trace_log_path=os.getenv("TRACE_LOG_PATH", "logs/agent_trace.jsonl"),
    )
