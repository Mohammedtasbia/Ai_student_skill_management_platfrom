"""Shared LLM enrichment and AI audit logging helpers for LangGraph agents."""

from __future__ import annotations

import time
from sqlalchemy.orm import Session

from backend.app.core.config import get_settings
from backend.app.models.entities import AILog


def generate_llm_explanation(prompt: str, fallback: str) -> str:
    """Use Gemini LLM for narrative explanations when GEMINI_API_KEY is set, with deterministic fallback."""
    settings = get_settings()
    if not settings.gemini_api_key:
        return fallback
    try:
        import google.generativeai as genai

        genai.configure(api_key=settings.gemini_api_key)
        model = genai.GenerativeModel(settings.gemini_model)
        response = model.generate_content(prompt)
        text = (getattr(response, "text", "") or "").strip()
        return text or fallback
    except Exception:
        return fallback


def record_agent_log(
    db: Session,
    *,
    user_id: int | None,
    agent_name: str,
    action: str,
    output_summary: str,
    start_time: float,
    status: str = "success",
) -> AILog:
    latency_ms = max(1, int((time.perf_counter() - start_time) * 1000))
    entry = AILog(
        user_id=user_id,
        agent_name=agent_name,
        action=action,
        output_summary=output_summary,
        latency_ms=latency_ms,
        status=status,
    )
    db.add(entry)
    db.flush()
    return entry
