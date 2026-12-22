"""FastAPI application entrypoint for SkillVista AI."""

from contextlib import asynccontextmanager

from app.core.config import get_settings
from app.routers import (
    accountability,
    admin,
    ai_analysis,
    assessments,
    auth,
    careers,
    certificates,
    health,
    reports,
    roadmaps,
    skills,
    students,
    study_materials,
)
from app.services.scheduler_service import (
    start_accountability_scheduler,
    stop_accountability_scheduler,
)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    start_accountability_scheduler()
    try:
        yield
    finally:
        stop_accountability_scheduler()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        description="Production API for the AI Student Skill Management Platform.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    prefix = settings.API_V1_PREFIX
    app.include_router(health.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix)
    app.include_router(students.router, prefix=prefix)
    app.include_router(skills.router, prefix=prefix)
    app.include_router(assessments.router, prefix=prefix)
    app.include_router(certificates.router, prefix=prefix)
    app.include_router(careers.router, prefix=prefix)
    app.include_router(ai_analysis.router, prefix=prefix)
    app.include_router(roadmaps.router, prefix=prefix)
    app.include_router(accountability.router, prefix=prefix)
    app.include_router(reports.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix)
    app.include_router(study_materials.router, prefix=prefix)

    @app.get("/")
    async def root() -> dict:
        return {"service": settings.APP_NAME, "docs": "/docs", "api_prefix": prefix}

    return app


app = create_app()
