"""Safe wrapper around SentenceTransformer embeddings for backend services."""

import os
import sys
from pathlib import Path
from typing import List, Optional

ROOT_DIR = Path(__file__).resolve().parents[3]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def safe_embed_text(text: str) -> Optional[List[float]]:
    """Compute a 384-dim embedding vector, returning None if disabled or unavailable."""
    if os.getenv("DISABLE_RUNTIME_EMBEDDINGS", "false").lower() == "true":
        return None
    if not text or not text.strip():
        return None
    try:
        from ai_engine.embeddings import get_embedding_service

        return get_embedding_service().embed_text(text.strip())
    except Exception:  # noqa: BLE001
        return None
