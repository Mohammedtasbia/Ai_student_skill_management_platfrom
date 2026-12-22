"""Shared JSON extraction & safe LLM invocation helper (Gemini API or Ollama) for AI agents."""

import json
import re
from typing import Type, TypeVar

import httpx
from langchain_core.messages import HumanMessage
from pydantic import BaseModel, ValidationError

from ai_engine.config import AIConfig, build_ollama_llm, get_ai_config

T = TypeVar("T", bound=BaseModel)


def _extract_json_block(raw_text: str) -> str:
    text = raw_text.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.DOTALL)
    if fence:
        return fence.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        return text[start : end + 1]
    return text


async def _invoke_gemini(prompt: str, cfg: AIConfig, json_mode: bool = True) -> str:
    if not cfg.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is empty. Add your Gemini API key in the root .env file.")

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{cfg.gemini_model}:generateContent"
    generation_config: dict = {
        "temperature": cfg.temperature,
        "maxOutputTokens": 2048,
    }
    if json_mode:
        generation_config["responseMimeType"] = "application/json"

    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": generation_config,
    }
    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": cfg.gemini_api_key,
    }

    async with httpx.AsyncClient(timeout=cfg.timeout_seconds) as client:
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code >= 400:
            try:
                err_msg = resp.json().get("error", {}).get("message", resp.text[:200])
            except Exception:  # noqa: BLE001
                err_msg = resp.text[:200]
            raise RuntimeError(f"HTTP {resp.status_code}: {err_msg}")
        data = resp.json()

    candidates = data.get("candidates") or []
    if not candidates:
        raise RuntimeError("Gemini returned no candidates.")
    parts = (candidates[0].get("content") or {}).get("parts") or []
    text = "".join(part.get("text", "") for part in parts if isinstance(part, dict)).strip()
    if not text:
        raise RuntimeError("Gemini returned empty text content.")
    return text


async def invoke_structured_agent(prompt: str, output_model: Type[T]) -> tuple[T | None, str | None]:
    """Invoke configured LLM (Gemini API or local Ollama), parse JSON, and validate output schema.

    Returns (validated_model, error_message). Never raises unhandled exceptions.
    """
    cfg = get_ai_config()
    provider_label = "Gemini" if cfg.active_provider == "gemini" else "Ollama"
    try:
        if cfg.active_provider == "gemini":
            content = await _invoke_gemini(prompt, cfg, json_mode=True)
        else:
            llm = build_ollama_llm(json_mode=True)
            response = await llm.ainvoke([HumanMessage(content=prompt)])
            content = response.content if isinstance(response.content, str) else str(response.content)

        json_str = _extract_json_block(content)
        data = json.loads(json_str)
        validated = output_model.model_validate(data)
        return validated, None
    except json.JSONDecodeError as exc:
        return None, f"Structured JSON parse error: {exc.msg}"
    except ValidationError as exc:
        fields = ", ".join(".".join(str(loc) for loc in err["loc"]) for err in exc.errors()[:3])
        return None, f"Structured output mismatch ({fields or 'schema'})"
    except Exception as exc:  # noqa: BLE001
        return None, f"{provider_label} invocation error ({type(exc).__name__}): {exc}"
