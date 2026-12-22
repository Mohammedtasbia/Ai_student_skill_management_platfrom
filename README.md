# SkillVista AI — AI Student Skill Management Platform

An intelligent, production-oriented SaaS platform built with **React + Vite + Tailwind CSS + Recharts**, **FastAPI + SQLAlchemy Async + Alembic**, **PostgreSQL (`pgvector`)**, **Argon2id + JWT RBAC**, **Sentence Transformers**, and a **4-Agent LangGraph + LangChain + Ollama** orchestration pipeline.

## Core Modules
1. **Student Registration & Login** (JWT Access/Refresh, Argon2id hashing, RBAC)
2. **Student Profile Management** (Academic courses, CGPA, interests, self-ratings)
3. **AI Skill Analysis Module** (Skill Analysis Agent + Skill Radar)
4. **Skill Gap Analysis Module** (Deterministic scoring + Skill Gap Agent)
5. **Career Recommendation Module** (Hybrid readiness + semantic alignment + Career Agent)
6. **Student Dashboard** (KPIs, charts, AI insights, roadmap preview, activity feed)
7. **Admin Module** (Student, Skill, Assessment, Career, and Resource CRUD + `is_demo` separation)
8. **Reports & Analytics Module** (Student & Admin reports with CSV/JSON exports)

## Project Structure
- `frontend/` — React SPA (Student & Admin Portals)
- `backend/` — FastAPI REST API, Auth, Deterministic Services
- `ai_engine/` — LangGraph 4-Agent Orchestrator, Prompts, Pydantic Validators, Sentence Transformers
- `database/` — PostgreSQL `pgvector` init SQL, Alembic migrations, Seed scripts
- `tests/` — Unit, Integration, and Frontend tests
- `deployment/` — Dockerfiles, Nginx, `docker-compose.yml`, GitHub Actions CI
- `docs/` — [Architecture](docs/architecture.md), [AI Agents](docs/ai_agents.md), [API Reference](docs/api_reference.md), [Setup Guide](docs/setup_guide.md)

## Running Tests
```bash
# Backend & AI Engine tests
.venv\Scripts\python.exe -m pytest -c backend\pyproject.toml tests

# Frontend unit test & production build
cd frontend
npm test
npm run build
```
