"""System healthcheck router."""

from app.core.config import get_settings
from app.core.database import get_db
from app.services.ai_orchestration_service import check_ollama_health
from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/health", tags=["System"])


@router.get("")
async def health_check(db: AsyncSession = Depends(get_db)) -> dict:
    db_ok = False
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:  # noqa: BLE001
        db_ok = False

    settings = get_settings()
    ollama = await check_ollama_health()
    return {
        "status": "healthy" if db_ok else "degraded",
        "database": "connected" if db_ok else "disconnected",
        "llm": {
            "active_provider": settings.active_llm_provider,
            "active_model": settings.active_llm_model,
            "gemini_configured": bool(settings.GEMINI_API_KEY.strip()),
        },
        "ollama": ollama,
    }
