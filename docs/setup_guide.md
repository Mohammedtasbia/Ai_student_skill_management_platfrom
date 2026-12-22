# Setup & Deployment Guide

## Prerequisites
- **PostgreSQL 16+** with the **`pgvector`** extension (recommended via Docker image `pgvector/pgvector:pg16`)
- **Python 3.11+** (tested on Python 3.13)
- **Node.js 20+**
- **Ollama** running locally with a pulled model (e.g., `ollama pull llama3.2:3b`)

## Option A: Full Docker Compose Deployment
```bash
cd deployment
docker compose up --build
```
- Frontend UI: `http://localhost`
- Backend API Docs: `http://localhost:8000/docs`
- Note: Pull your Ollama model inside the Ollama container if needed:
  `docker exec -it skillvista_ollama ollama pull llama3.2:3b`

## Option B: Local Development Setup
1. Copy `.env.example` to `.env` and configure `DATABASE_URL` / `DATABASE_SYNC_URL` to point to your PostgreSQL (`pgvector`) instance.
2. Enable `pgvector` and run Alembic migrations & seeds:
   ```bash
   cd backend
   alembic upgrade head
   python ../database/seeds/seed_data.py
   python ../database/seeds/generate_embeddings.py
   ```
3. Start the FastAPI backend:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
4. Start the React frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Seeded Accounts
- **Admin (`is_demo=False`)**: `admin@skillvista.ai` / `Admin@1234`
- **Demo Student (`is_demo=True`)**: `abhinav.demo@skillvista.ai` / `Student@1234`
