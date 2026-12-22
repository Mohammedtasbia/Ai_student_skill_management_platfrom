"""Secure PDF Study Material storage, validation, authorization, download tracking, and stats."""

import hashlib
import io
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Tuple

from app.models import (
    ActivityLog,
    MaterialCategory,
    MaterialDownload,
    MaterialPermission,
    MaterialSubject,
    StudyMaterial,
    User,
)
from app.schemas.study_material import (
    MaterialCategoryCreate,
    MaterialCategoryResponse,
    MaterialDownloadHistoryItem,
    MaterialStatsResponse,
    MaterialSubjectCreate,
    MaterialSubjectResponse,
    RecentDownloadEvent,
    StudyMaterialResponse,
    StudyMaterialUpdate,
    TopMaterialStat,
)
from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader
from sqlalchemy import desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

STUDY_MATERIAL_STORAGE_ROOT = (
    Path(__file__).resolve().parents[2] / "storage" / "study_materials"
)
PDF_STORAGE_ROOT = STUDY_MATERIAL_STORAGE_ROOT / "pdfs"
THUMBNAIL_STORAGE_ROOT = STUDY_MATERIAL_STORAGE_ROOT / "thumbnails"

MAX_PDF_BYTES = 25 * 1024 * 1024  # 25 MB
MAX_THUMBNAIL_BYTES = 3 * 1024 * 1024  # 3 MB
ALLOWED_PDF_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
    "",
}
ALLOWED_THUMBNAIL_EXTENSIONS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
}


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (value or "").strip().lower()).strip("-")
    return slug or f"cat-{uuid.uuid4().hex[:6]}"


def _safe_filename(name: str, fallback: str = "document.pdf") -> str:
    base = Path(name or fallback).name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip(" ._")
    return cleaned[:160] or fallback


def _ensure_storage_dirs() -> None:
    PDF_STORAGE_ROOT.mkdir(parents=True, exist_ok=True)
    THUMBNAIL_STORAGE_ROOT.mkdir(parents=True, exist_ok=True)


def _safe_resolve_under(root: Path, stored_name: str) -> Path:
    root_resolved = root.resolve()
    candidate = (root_resolved / Path(stored_name).name).resolve()
    if candidate.parent != root_resolved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid storage reference.",
        )
    return candidate


def _delete_stored_file(root: Path, stored_name: str | None) -> None:
    if not stored_name:
        return
    try:
        path = _safe_resolve_under(root, stored_name)
        if path.exists() and path.is_file():
            path.unlink()
    except OSError:
        pass


async def _validate_and_read_pdf(file: UploadFile) -> Tuple[bytes, str, int, str]:
    orig_name = _safe_filename(file.filename or "study_material.pdf")
    ext = Path(orig_name).suffix.lower()
    if ext != ".pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) files are accepted for study materials.",
        )
    ctype = (file.content_type or "").lower().split(";")[0].strip()
    if ctype not in ALLOWED_PDF_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid MIME type. Expected application/pdf.",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )
    if len(raw) > MAX_PDF_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="PDF file exceeds the maximum allowed size of 25 MB.",
        )

    head = raw[:1024]
    if b"<script" in head.lower() or b"<html" in head.lower() or b"<!doctype" in head.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Rejected potentially malicious file payload.",
        )
    if not head.lstrip().startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File header does not match a valid PDF signature (%PDF-).",
        )

    try:
        reader = PdfReader(io.BytesIO(raw))
        page_count = len(reader.pages)
        if page_count < 1:
            raise ValueError("PDF contains zero pages.")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is corrupted or not a readable PDF document.",
        ) from exc

    file_hash = hashlib.sha256(raw).hexdigest()
    return raw, orig_name, page_count, file_hash


async def _validate_and_read_thumbnail(thumb: UploadFile) -> Tuple[bytes, str, str]:
    orig_name = _safe_filename(thumb.filename or "thumb.png", fallback="thumb.png")
    ext = Path(orig_name).suffix.lower()
    if ext not in ALLOWED_THUMBNAIL_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Thumbnail must be a PNG, JPG, JPEG, or WEBP image.",
        )
    raw = await thumb.read()
    if not raw:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded thumbnail is empty.",
        )
    if len(raw) > MAX_THUMBNAIL_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Thumbnail image exceeds maximum size of 3 MB.",
        )

    valid_magic = (
        raw.startswith(b"\x89PNG\r\n\x1a\n")
        or raw.startswith(b"\xff\xd8\xff")
        or (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")
    )
    if not valid_magic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Thumbnail file bytes do not match a valid PNG/JPEG/WEBP image.",
        )
    return raw, ext, ALLOWED_THUMBNAIL_EXTENSIONS[ext]


def _evaluate_permissions(
    material: StudyMaterial,
    user: User,
) -> Tuple[bool, bool, str | None]:
    """Determine (can_view, can_download, semester_filter) without leaking unpublished content."""
    if user.role in {"admin", "teacher"}:
        first_sem = next(
            (p.semester_filter for p in (material.permissions or []) if p.semester_filter),
            None,
        )
        return True, True, first_sem

    if not material.is_published:
        return False, False, None

    perms = list(material.permissions or [])
    if not perms:
        return True, True, None

    # Prefer user-specific rule, else role='student' or wildcard role rule
    user_rule = next((p for p in perms if p.user_id == user.id), None)
    role_rule = next(
        (p for p in perms if p.user_id is None and p.role in {"student", None}),
        None,
    )
    rule = user_rule or role_rule
    if not rule:
        # Material has explicit user-restricted permissions that exclude this student
        return False, False, None
    return bool(rule.can_view), bool(rule.can_download), rule.semester_filter


def _serialize_material(
    m: StudyMaterial,
    user: User,
    user_download_map: dict[uuid.UUID, datetime] | None = None,
) -> StudyMaterialResponse:
    can_view, can_download, semester_filter = _evaluate_permissions(m, user)
    last_dl = (user_download_map or {}).get(m.id)
    return StudyMaterialResponse(
        id=m.id,
        title=m.title,
        description=m.description,
        subject_id=m.subject_id,
        subject_name=m.subject.name if m.subject else "General",
        subject_code=m.subject.code if m.subject else None,
        category_id=m.category_id,
        category_name=m.category.name if m.category else "Notes",
        category_color=m.category.color_tag if m.category else "cyan",
        topic=m.topic,
        academic_year=m.academic_year,
        semester=m.semester,
        file_name=m.file_name,
        mime_type=m.mime_type,
        file_size_bytes=m.file_size_bytes,
        file_hash=m.file_hash,
        page_count=m.page_count,
        has_thumbnail=bool(m.thumbnail_file_name),
        is_published=m.is_published,
        published_at=m.published_at,
        download_count=m.download_count or 0,
        can_view=can_view,
        can_download=can_download,
        semester_filter=semester_filter,
        user_downloaded=last_dl is not None,
        last_downloaded_at=last_dl,
        created_at=m.created_at,
        updated_at=m.updated_at,
    )


async def list_categories(db: AsyncSession) -> list[MaterialCategoryResponse]:
    res = await db.execute(select(MaterialCategory).order_by(MaterialCategory.name.asc()))
    return [MaterialCategoryResponse.model_validate(c) for c in res.scalars().all()]


async def create_category(
    db: AsyncSession,
    payload: MaterialCategoryCreate,
) -> MaterialCategoryResponse:
    name = payload.name.strip()
    existing = await db.execute(
        select(MaterialCategory).where(func.lower(MaterialCategory.name) == name.lower())
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Category already exists.")

    cat = MaterialCategory(
        name=name,
        slug=_slugify(name),
        description=payload.description,
        color_tag=payload.color_tag or "cyan",
    )
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return MaterialCategoryResponse.model_validate(cat)


async def list_subjects(db: AsyncSession) -> list[MaterialSubjectResponse]:
    res = await db.execute(select(MaterialSubject).order_by(MaterialSubject.name.asc()))
    return [MaterialSubjectResponse.model_validate(s) for s in res.scalars().all()]


async def create_subject(
    db: AsyncSession,
    payload: MaterialSubjectCreate,
) -> MaterialSubjectResponse:
    name = payload.name.strip()
    existing = await db.execute(
        select(MaterialSubject).where(func.lower(MaterialSubject.name) == name.lower())
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Subject already exists.")

    subj = MaterialSubject(
        name=name,
        code=payload.code.strip() if payload.code else None,
        description=payload.description,
        semester_hint=payload.semester_hint,
    )
    db.add(subj)
    await db.commit()
    await db.refresh(subj)
    return MaterialSubjectResponse.model_validate(subj)


async def list_study_materials(
    db: AsyncSession,
    user: User,
    q: str | None = None,
    subject_id: uuid.UUID | None = None,
    category_id: uuid.UUID | None = None,
    semester: str | None = None,
    include_unpublished: bool = False,
) -> list[StudyMaterialResponse]:
    stmt = (
        select(StudyMaterial)
        .options(
            selectinload(StudyMaterial.subject),
            selectinload(StudyMaterial.category),
            selectinload(StudyMaterial.permissions),
        )
        .order_by(desc(StudyMaterial.created_at))
    )

    if user.role not in {"admin", "teacher"} or not include_unpublished:
        if user.role not in {"admin", "teacher"}:
            stmt = stmt.where(StudyMaterial.is_published.is_(True))

    if subject_id:
        stmt = stmt.where(StudyMaterial.subject_id == subject_id)
    if category_id:
        stmt = stmt.where(StudyMaterial.category_id == category_id)
    if semester:
        stmt = stmt.where(StudyMaterial.semester == semester)

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        stmt = stmt.join(MaterialSubject, StudyMaterial.subject_id == MaterialSubject.id).where(
            or_(
                StudyMaterial.title.ilike(pattern),
                StudyMaterial.topic.ilike(pattern),
                StudyMaterial.description.ilike(pattern),
                MaterialSubject.name.ilike(pattern),
            )
        )

    res = await db.execute(stmt)
    materials = list(res.scalars().all())

    dl_res = await db.execute(
        select(MaterialDownload.material_id, func.max(MaterialDownload.downloaded_at))
        .where(
            MaterialDownload.user_id == user.id,
            MaterialDownload.action_type.in_(["download", "offline_save"]),
        )
        .group_by(MaterialDownload.material_id)
    )
    user_dl_map = {row[0]: row[1] for row in dl_res.all()}

    items: list[StudyMaterialResponse] = []
    for m in materials:
        can_view, _, _ = _evaluate_permissions(m, user)
        if not can_view:
            continue
        items.append(_serialize_material(m, user, user_dl_map))
    return items


async def get_study_material_detail(
    db: AsyncSession,
    user: User,
    material_id: uuid.UUID,
) -> StudyMaterialResponse:
    m = await _get_authorized_material(db, user, material_id, require_download=False)
    return _serialize_material(m, user)


async def _get_authorized_material(
    db: AsyncSession,
    user: User,
    material_id: uuid.UUID,
    require_download: bool = False,
) -> StudyMaterial:
    res = await db.execute(
        select(StudyMaterial)
        .options(
            selectinload(StudyMaterial.subject),
            selectinload(StudyMaterial.category),
            selectinload(StudyMaterial.permissions),
        )
        .where(StudyMaterial.id == material_id)
    )
    m = res.scalar_one_or_none()
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study material not found.")

    can_view, can_download, _ = _evaluate_permissions(m, user)
    if not can_view:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this study material.",
        )
    if require_download and not can_download:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Downloading is disabled for your account on this document.",
        )
    return m


async def upload_study_material(
    db: AsyncSession,
    user: User,
    file: UploadFile,
    title: str,
    description: str,
    subject_id: uuid.UUID,
    category_id: uuid.UUID,
    topic: str,
    academic_year: str,
    semester: str,
    is_published: bool = True,
    can_download: bool = True,
    thumbnail: UploadFile | None = None,
) -> StudyMaterialResponse:
    subj = await db.scalar(select(MaterialSubject).where(MaterialSubject.id == subject_id))
    if not subj:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
    cat = await db.scalar(select(MaterialCategory).where(MaterialCategory.id == category_id))
    if not cat:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")

    pdf_bytes, orig_name, page_count, file_hash = await _validate_and_read_pdf(file)

    thumb_stored_name: str | None = None
    thumb_mime: str | None = None
    thumb_bytes: bytes | None = None
    if thumbnail and thumbnail.filename:
        thumb_bytes, thumb_ext, thumb_mime = await _validate_and_read_thumbnail(thumbnail)
        thumb_stored_name = f"{uuid.uuid4()}{thumb_ext}"

    _ensure_storage_dirs()
    pdf_stored_name = f"{uuid.uuid4()}.pdf"
    pdf_path = _safe_resolve_under(PDF_STORAGE_ROOT, pdf_stored_name)
    pdf_path.write_bytes(pdf_bytes)

    if thumb_bytes and thumb_stored_name:
        thumb_path = _safe_resolve_under(THUMBNAIL_STORAGE_ROOT, thumb_stored_name)
        thumb_path.write_bytes(thumb_bytes)

    now = datetime.now(timezone.utc)
    mat = StudyMaterial(
        title=title.strip(),
        description=description.strip(),
        subject_id=subject_id,
        category_id=category_id,
        topic=topic.strip(),
        academic_year=academic_year.strip() or "2026-2027",
        semester=semester.strip(),
        file_name=orig_name,
        stored_file_name=pdf_stored_name,
        mime_type="application/pdf",
        file_size_bytes=len(pdf_bytes),
        file_hash=file_hash,
        page_count=page_count,
        thumbnail_file_name=thumb_stored_name,
        thumbnail_mime_type=thumb_mime,
        is_published=is_published,
        published_at=now if is_published else None,
        uploaded_by=user.id,
        download_count=0,
    )
    db.add(mat)
    await db.flush()

    db.add(
        MaterialPermission(
            material_id=mat.id,
            role="student",
            can_view=True,
            can_download=can_download,
        )
    )
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="study_material_uploaded",
            description=f"Uploaded PDF study material '{mat.title}' ({subj.name})",
        )
    )
    await db.commit()

    refreshed = await _get_authorized_material(db, user, mat.id)
    return _serialize_material(refreshed, user)


async def update_study_material(
    db: AsyncSession,
    user: User,
    material_id: uuid.UUID,
    payload: StudyMaterialUpdate,
) -> StudyMaterialResponse:
    mat = await _get_authorized_material(db, user, material_id)

    if payload.subject_id is not None:
        subj = await db.scalar(select(MaterialSubject).where(MaterialSubject.id == payload.subject_id))
        if not subj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
        mat.subject_id = payload.subject_id

    if payload.category_id is not None:
        cat = await db.scalar(select(MaterialCategory).where(MaterialCategory.id == payload.category_id))
        if not cat:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Category not found.")
        mat.category_id = payload.category_id

    if payload.title is not None:
        mat.title = payload.title.strip()
    if payload.description is not None:
        mat.description = payload.description.strip()
    if payload.topic is not None:
        mat.topic = payload.topic.strip()
    if payload.academic_year is not None:
        mat.academic_year = payload.academic_year.strip()
    if payload.semester is not None:
        mat.semester = payload.semester.strip()
    if payload.is_published is not None:
        mat.is_published = payload.is_published
        if payload.is_published and mat.published_at is None:
            mat.published_at = datetime.now(timezone.utc)

    if payload.can_download is not None or payload.semester_filter is not None:
        student_rule = next(
            (p for p in (mat.permissions or []) if p.user_id is None and p.role == "student"),
            None,
        )
        if not student_rule:
            student_rule = MaterialPermission(
                material_id=mat.id,
                role="student",
                can_view=True,
                can_download=payload.can_download if payload.can_download is not None else True,
                semester_filter=payload.semester_filter,
            )
            db.add(student_rule)
        else:
            if payload.can_download is not None:
                student_rule.can_download = payload.can_download
            if payload.semester_filter is not None:
                student_rule.semester_filter = payload.semester_filter or None

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="study_material_updated",
            description=f"Updated study material '{mat.title}'",
        )
    )
    await db.commit()
    refreshed = await _get_authorized_material(db, user, mat.id)
    return _serialize_material(refreshed, user)


async def replace_study_material_files(
    db: AsyncSession,
    user: User,
    material_id: uuid.UUID,
    file: UploadFile | None = None,
    thumbnail: UploadFile | None = None,
) -> StudyMaterialResponse:
    if (not file or not file.filename) and (not thumbnail or not thumbnail.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a replacement PDF file and/or thumbnail image.",
        )

    mat = await _get_authorized_material(db, user, material_id)
    _ensure_storage_dirs()

    old_pdf = mat.stored_file_name
    old_thumb = mat.thumbnail_file_name
    new_pdf_name: str | None = None
    new_thumb_name: str | None = None

    if file and file.filename:
        pdf_bytes, orig_name, page_count, file_hash = await _validate_and_read_pdf(file)
        new_pdf_name = f"{uuid.uuid4()}.pdf"
        _safe_resolve_under(PDF_STORAGE_ROOT, new_pdf_name).write_bytes(pdf_bytes)
        mat.file_name = orig_name
        mat.stored_file_name = new_pdf_name
        mat.file_size_bytes = len(pdf_bytes)
        mat.file_hash = file_hash
        mat.page_count = page_count

    if thumbnail and thumbnail.filename:
        thumb_bytes, thumb_ext, thumb_mime = await _validate_and_read_thumbnail(thumbnail)
        new_thumb_name = f"{uuid.uuid4()}{thumb_ext}"
        _safe_resolve_under(THUMBNAIL_STORAGE_ROOT, new_thumb_name).write_bytes(thumb_bytes)
        mat.thumbnail_file_name = new_thumb_name
        mat.thumbnail_mime_type = thumb_mime

    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="study_material_replaced",
            description=f"Replaced files for study material '{mat.title}'",
        )
    )
    await db.commit()

    if new_pdf_name and old_pdf != new_pdf_name:
        _delete_stored_file(PDF_STORAGE_ROOT, old_pdf)
    if new_thumb_name and old_thumb and old_thumb != new_thumb_name:
        _delete_stored_file(THUMBNAIL_STORAGE_ROOT, old_thumb)

    refreshed = await _get_authorized_material(db, user, mat.id)
    return _serialize_material(refreshed, user)


async def delete_study_material(
    db: AsyncSession,
    user: User,
    material_id: uuid.UUID,
) -> None:
    mat = await _get_authorized_material(db, user, material_id)
    old_pdf = mat.stored_file_name
    old_thumb = mat.thumbnail_file_name
    title = mat.title

    await db.delete(mat)
    db.add(
        ActivityLog(
            user_id=user.id,
            action_type="study_material_deleted",
            description=f"Deleted study material '{title}'",
        )
    )
    await db.commit()
    _delete_stored_file(PDF_STORAGE_ROOT, old_pdf)
    _delete_stored_file(THUMBNAIL_STORAGE_ROOT, old_thumb)


async def resolve_pdf_for_delivery(
    db: AsyncSession,
    user: User,
    material_id: uuid.UUID,
    action_type: str = "download",
    device_info: str | None = None,
) -> Tuple[Path, str]:
    require_dl = action_type in {"download", "offline_save"}
    mat = await _get_authorized_material(db, user, material_id, require_download=require_dl)
    file_path = _safe_resolve_under(PDF_STORAGE_ROOT, mat.stored_file_name)
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored PDF document is unavailable.",
        )

    db.add(
        MaterialDownload(
            material_id=mat.id,
            user_id=user.id,
            action_type=action_type,
            file_size_bytes=mat.file_size_bytes,
            device_info=(device_info or "")[:160] or None,
        )
    )
    if action_type in {"download", "offline_save"}:
        mat.download_count = (mat.download_count or 0) + 1
    await db.commit()
    return file_path, mat.file_name


async def resolve_thumbnail_for_delivery(
    db: AsyncSession,
    user: User,
    material_id: uuid.UUID,
) -> Tuple[Path, str]:
    mat = await _get_authorized_material(db, user, material_id, require_download=False)
    if not mat.thumbnail_file_name:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Thumbnail not found for this material.",
        )
    path = _safe_resolve_under(THUMBNAIL_STORAGE_ROOT, mat.thumbnail_file_name)
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stored thumbnail file is missing.",
        )
    return path, mat.thumbnail_mime_type or "image/png"


async def list_user_downloads(
    db: AsyncSession,
    user: User,
) -> list[MaterialDownloadHistoryItem]:
    res = await db.execute(
        select(MaterialDownload)
        .options(
            selectinload(MaterialDownload.material).selectinload(StudyMaterial.subject),
        )
        .where(MaterialDownload.user_id == user.id)
        .order_by(desc(MaterialDownload.downloaded_at))
        .limit(100)
    )
    items: list[MaterialDownloadHistoryItem] = []
    for dl in res.scalars().all():
        if not dl.material:
            continue
        items.append(
            MaterialDownloadHistoryItem(
                id=dl.id,
                material_id=dl.material_id,
                material_title=dl.material.title,
                subject_name=dl.material.subject.name if dl.material.subject else "General",
                semester=dl.material.semester,
                file_name=dl.material.file_name,
                file_size_bytes=dl.file_size_bytes,
                action_type=dl.action_type,
                downloaded_at=dl.downloaded_at,
            )
        )
    return items


async def get_material_statistics(db: AsyncSession) -> MaterialStatsResponse:
    mat_res = await db.execute(
        select(StudyMaterial)
        .options(
            selectinload(StudyMaterial.subject),
            selectinload(StudyMaterial.downloads),
        )
        .order_by(desc(StudyMaterial.download_count), desc(StudyMaterial.created_at))
    )
    materials = list(mat_res.scalars().all())

    dl_res = await db.execute(
        select(MaterialDownload)
        .options(
            selectinload(MaterialDownload.material),
            selectinload(MaterialDownload.user),
        )
        .order_by(desc(MaterialDownload.downloaded_at))
        .limit(50)
    )
    recent_dl_rows = list(dl_res.scalars().all())

    unique_users_res = await db.execute(
        select(func.count(func.distinct(MaterialDownload.user_id)))
    )
    unique_downloaders = int(unique_users_res.scalar() or 0)

    total_downloads = 0
    total_previews = 0
    total_offline_saves = 0
    top_stats: list[TopMaterialStat] = []

    for m in materials:
        dls = list(m.downloads or [])
        dl_cnt = sum(1 for d in dls if d.action_type == "download")
        prev_cnt = sum(1 for d in dls if d.action_type == "preview")
        off_cnt = sum(1 for d in dls if d.action_type == "offline_save")
        total_downloads += dl_cnt
        total_previews += prev_cnt
        total_offline_saves += off_cnt
        top_stats.append(
            TopMaterialStat(
                material_id=m.id,
                title=m.title,
                subject_name=m.subject.name if m.subject else "General",
                semester=m.semester,
                is_published=m.is_published,
                download_count=max(m.download_count or 0, dl_cnt + off_cnt),
                preview_count=prev_cnt,
                offline_save_count=off_cnt,
                file_size_bytes=m.file_size_bytes,
            )
        )

    recent_events = [
        RecentDownloadEvent(
            id=d.id,
            material_id=d.material_id,
            material_title=d.material.title if d.material else "Removed Material",
            user_email=d.user.email if d.user else "Unknown",
            action_type=d.action_type,
            downloaded_at=d.downloaded_at,
        )
        for d in recent_dl_rows
    ]

    return MaterialStatsResponse(
        total_materials=len(materials),
        published_materials=sum(1 for m in materials if m.is_published),
        unpublished_materials=sum(1 for m in materials if not m.is_published),
        total_storage_bytes=sum(m.file_size_bytes for m in materials),
        total_downloads=total_downloads,
        total_previews=total_previews,
        total_offline_saves=total_offline_saves,
        unique_downloaders=unique_downloaders,
        top_materials=top_stats,
        recent_downloads=recent_events,
    )
