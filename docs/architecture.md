# System Architecture

SkillVista AI separates presentation, API orchestration, business/mathematical logic, AI reasoning, and persistence into clean layers:

1. **Frontend (`frontend/`)**: React 18, Vite, Tailwind CSS, Recharts, Lucide React, and Axios with automatic JWT refresh interceptors. Separate role-guarded experiences for Students (9 views) and Administrators (7 views).
2. **Backend API (`backend/`)**: FastAPI with Pydantic v2 DTOs, Argon2id password hashing (`pwdlib`), JWT access/refresh tokens, and RBAC dependencies (`require_student`, `require_admin`).
3. **Deterministic Services (`backend/app/services/`)**: All score blending (`75% assessment + 25% self-rating`), weighted career readiness, gap severity classification, and CSV/JSON reporting run deterministically in Python.
4. **AI Multi-Agent Engine (`ai_engine/`)**: A 4-node LangGraph `StateGraph` (`Skill Analysis -> Career Recommendation -> Skill Gap Analysis -> Personalized Learning`) powered by LangChain + Ollama (`llama3.2:3b` default) and Sentence Transformers (`all-MiniLM-L6-v2`).
5. **Database (`database/`)**: PostgreSQL 16 + `pgvector` (384-dim embeddings) managed via SQLAlchemy 2.0 Async and Alembic migrations.
