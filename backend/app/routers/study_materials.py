"""FastAPI router for PDF Study Material Management, Authorized Previews, Downloads, and Stats."""

import uuid

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_admin_or_teacher
from app.models import User
from app.schemas.study_material import (
    MaterialCategoryCreate,
    MaterialCategoryResponse,
    MaterialDownloadHistoryItem,
    MaterialStatsResponse,
    MaterialSubjectCreate,
    MaterialSubjectResponse,
    StudyMaterialPublishRequest,
    StudyMaterialResponse,
    StudyMaterialUpdate,
)
from app.services.study_material_service import (
    create_category,
    create_subject,
    delete_study_material,
    get_material_statistics,
    get_study_material_detail,
    list_categories,
    list_study_materials,
    list_subjects,
    list_user_downloads,
    replace_study_material_files,
    resolve_pdf_for_delivery,
    resolve_thumbnail_for_delivery,
    update_study_material,
    upload_study_material,
)
from fastapi import APIRouter, Depends, File, Form, Header, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/study-materials", tags=["PDF Study Materials"])


@router.get("/categories", response_model=list[MaterialCategoryResponse])
async def get_categories(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MaterialCategoryResponse]:
    return await list_categories(db)


@router.post("/categories", response_model=MaterialCategoryResponse, status_code=201)
async def add_category(
    payload: MaterialCategoryCreate,
    _: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> MaterialCategoryResponse:
    return await create_category(db, payload)


@router.get("/subjects", response_model=list[MaterialSubjectResponse])
async def get_subjects(
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MaterialSubjectResponse]:
    return await list_subjects(db)


@router.post("/subjects", response_model=MaterialSubjectResponse, status_code=201)
async def add_subject(
    payload: MaterialSubjectCreate,
    _: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> MaterialSubjectResponse:
    return await create_subject(db, payload)


@router.get("/downloads/me", response_model=list[MaterialDownloadHistoryItem])
async def get_my_downloads(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[MaterialDownloadHistoryItem]:
    return await list_user_downloads(db, user)


@router.get("/stats/overview", response_model=MaterialStatsResponse)
async def get_stats_overview(
    _: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> MaterialStatsResponse:
    return await get_material_statistics(db)


@router.get("", response_model=list[StudyMaterialResponse])
async def get_materials(
    q: str | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    category_id: uuid.UUID | None = Query(default=None),
    semester: str | None = Query(default=None),
    include_unpublished: bool = Query(default=False),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[StudyMaterialResponse]:
    return await list_study_materials(
        db=db,
        user=user,
        q=q,
        subject_id=subject_id,
        category_id=category_id,
        semester=semester,
        include_unpublished=include_unpublished,
    )


@router.post("", response_model=StudyMaterialResponse, status_code=201)
async def create_material(
    title: str = Form(..., min_length=2, max_length=220),
    description: str = Form(..., min_length=4, max_length=4000),
    subject_id: uuid.UUID = Form(...),
    category_id: uuid.UUID = Form(...),
    topic: str = Form(..., min_length=2, max_length=160),
    academic_year: str = Form(default="2026-2027"),
    semester: str = Form(..., min_length=2, max_length=40),
    is_published: bool = Form(default=True),
    can_download: bool = Form(default=True),
    file: UploadFile = File(...),
    thumbnail: UploadFile | None = File(default=None),
    user: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> StudyMaterialResponse:
    return await upload_study_material(
        db=db,
        user=user,
        file=file,
        title=title,
        description=description,
        subject_id=subject_id,
        category_id=category_id,
        topic=topic,
        academic_year=academic_year,
        semester=semester,
        is_published=is_published,
        can_download=can_download,
        thumbnail=thumbnail,
    )


@router.get("/{material_id}", response_model=StudyMaterialResponse)
async def get_material(
    material_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> StudyMaterialResponse:
    return await get_study_material_detail(db, user, material_id)


@router.patch("/{material_id}", response_model=StudyMaterialResponse)
async def edit_material(
    material_id: uuid.UUID,
    payload: StudyMaterialUpdate,
    user: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> StudyMaterialResponse:
    return await update_study_material(db, user, material_id, payload)


@router.post("/{material_id}/publish", response_model=StudyMaterialResponse)
async def set_publish_state(
    material_id: uuid.UUID,
    payload: StudyMaterialPublishRequest,
    user: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> StudyMaterialResponse:
    return await update_study_material(
        db, user, material_id, StudyMaterialUpdate(is_published=payload.is_published)
    )


@router.put("/{material_id}/replace", response_model=StudyMaterialResponse)
async def replace_material_files(
    material_id: uuid.UUID,
    file: UploadFile | None = File(default=None),
    thumbnail: UploadFile | None = File(default=None),
    user: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> StudyMaterialResponse:
    return await replace_study_material_files(db, user, material_id, file=file, thumbnail=thumbnail)


@router.delete("/{material_id}", status_code=204)
async def remove_material(
    material_id: uuid.UUID,
    user: User = Depends(require_admin_or_teacher),
    db: AsyncSession = Depends(get_db),
) -> None:
    await delete_study_material(db, user, material_id)


@router.get("/{material_id}/preview")
async def preview_material_pdf(
    material_id: uuid.UUID,
    user_agent: str | None = Header(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    file_path, file_name = await resolve_pdf_for_delivery(
        db, user, material_id, action_type="preview", device_info=user_agent
    )
    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{file_name}"'},
    )


@router.get("/{material_id}/download")
async def download_material_pdf(
    material_id: uuid.UUID,
    mode: str = Query(default="download", pattern="^(download|offline)$"),
    user_agent: str | None = Header(default=None),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    action = "offline_save" if mode == "offline" else "download"
    file_path, file_name = await resolve_pdf_for_delivery(
        db, user, material_id, action_type=action, device_info=user_agent
    )
    return FileResponse(
        path=file_path,
        filename=file_name,
        media_type="application/pdf",
    )


@router.get("/{material_id}/thumbnail")
async def get_material_thumbnail(
    material_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileResponse:
    thumb_path, mime_type = await resolve_thumbnail_for_delivery(db, user, material_id)
    return FileResponse(path=thumb_path, media_type=mime_type)
