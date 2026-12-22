"""Configuration and LLM client factory (Gemini API or local Ollama) for ai_engine."""

import os
from functools import lru_cache
from pathlib import Path

from langchain_ollama import ChatOllama

ROOT_DIR = Path(__file__).resolve().parents[1]


def _read_root_dotenv() -> dict[str, str]:
    """Read key=value pairs from root .env as a fallback when not exported to os.environ."""
    env_path = ROOT_DIR / ".env"
    if not env_path.is_file():
        return {}
    parsed: dict[str, str] = {}
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            parsed[key] = val
    return parsed


class AIConfig:
    def __init__(self) -> None:
        dotenv = _read_root_dotenv()

        def _get(key: str, default: str) -> str:
            if key in os.environ:
                return os.environ[key]
            return dotenv.get(key, default)

        self.llm_provider: str = _get("LLM_PROVIDER", "auto").strip().lower()
        self.gemini_api_key: str = _get("GEMINI_API_KEY", "").strip()
        self.gemini_model: str = _get("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash"

        self.ollama_base_url: str = _get("OLLAMA_BASE_URL", "http://localhost:11434")
        self.ollama_model: str = _get("OLLAMA_MODEL", "llama3.2:3b")
        self.temperature: float = float(_get("OLLAMA_TEMPERATURE", "0.1"))
        self.timeout_seconds: int = int(_get("OLLAMA_TIMEOUT_SECONDS", "120"))
        self.embedding_model_name: str = _get(
            "EMBEDDING_MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2"
        )

    @property
    def active_provider(self) -> str:
        if self.llm_provider in {"gemini", "ollama"}:
            return self.llm_provider
        return "gemini" if self.gemini_api_key else "ollama"

    @property
    def active_model(self) -> str:
        return self.gemini_model if self.active_provider == "gemini" else self.ollama_model


@lru_cache
def get_ai_config() -> AIConfig:
    return AIConfig()


def build_ollama_llm(json_mode: bool = True) -> ChatOllama:
    """Create a configured ChatOllama instance with deterministic low temperature."""
    cfg = get_ai_config()
    return ChatOllama(
        base_url=cfg.ollama_base_url,
        model=cfg.ollama_model,
        temperature=cfg.temperature,
        format="json" if json_mode else None,
        num_ctx=2048,
        num_predict=1600,
        keep_alive="15m",
        client_kwargs={"timeout": cfg.timeout_seconds},
    )
