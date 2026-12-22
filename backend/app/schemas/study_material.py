"""Pydantic schemas for PDF Study Materials, Subjects, Categories, Permissions, and Stats."""

import uuid
from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class MaterialCategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: Optional[str] = Field(default=None, max_length=500)
    color_tag: str = Field(default="cyan", max_length=32)


class MaterialCategoryResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    description: Optional[str] = None
    color_tag: str
    created_at: datetime

    model_config = {"from_attributes": True}


class MaterialSubjectCreate(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    code: Optional[str] = Field(default=None, max_length=32)
    description: Optional[str] = Field(default=None, max_length=500)
    semester_hint: Optional[str] = Field(default=None, max_length=40)


class MaterialSubjectResponse(BaseModel):
    id: uuid.UUID
    name: str
    code: Optional[str] = None
    description: Optional[str] = None
    semester_hint: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class MaterialPermissionPayload(BaseModel):
    role: Optional[Literal["student", "admin", "teacher"]] = "student"
    user_id: Optional[uuid.UUID] = None
    semester_filter: Optional[str] = Field(default=None, max_length=40)
    can_view: bool = True
    can_download: bool = True


class StudyMaterialUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=220)
    description: Optional[str] = Field(default=None, min_length=4, max_length=4000)
    subject_id: Optional[uuid.UUID] = None
    category_id: Optional[uuid.UUID] = None
    topic: Optional[str] = Field(default=None, min_length=2, max_length=160)
    academic_year: Optional[str] = Field(default=None, min_length=4, max_length=32)
    semester: Optional[str] = Field(default=None, min_length=2, max_length=40)
    is_published: Optional[bool] = None
    can_download: Optional[bool] = None
    semester_filter: Optional[str] = Field(default=None, max_length=40)


class StudyMaterialPublishRequest(BaseModel):
    is_published: bool


class StudyMaterialResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str
    subject_id: uuid.UUID
    subject_name: str
    subject_code: Optional[str] = None
    category_id: uuid.UUID
    category_name: str
    category_color: str = "cyan"
    topic: str
    academic_year: str
    semester: str
    file_name: str
    mime_type: str
    file_size_bytes: int
    file_hash: str
    page_count: int
    has_thumbnail: bool
    is_published: bool
    published_at: Optional[datetime] = None
    download_count: int
    can_view: bool = True
    can_download: bool = True
    semester_filter: Optional[str] = None
    user_downloaded: bool = False
    last_downloaded_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime


class MaterialDownloadHistoryItem(BaseModel):
    id: uuid.UUID
    material_id: uuid.UUID
    material_title: str
    subject_name: str
    semester: str
    file_name: str
    file_size_bytes: int
    action_type: str
    downloaded_at: datetime


class TopMaterialStat(BaseModel):
    material_id: uuid.UUID
    title: str
    subject_name: str
    semester: str
    is_published: bool
    download_count: int
    preview_count: int
    offline_save_count: int
    file_size_bytes: int


class RecentDownloadEvent(BaseModel):
    id: uuid.UUID
    material_id: uuid.UUID
    material_title: str
    user_email: str
    action_type: str
    downloaded_at: datetime


class MaterialStatsResponse(BaseModel):
    total_materials: int
    published_materials: int
    unpublished_materials: int
    total_storage_bytes: int
    total_downloads: int
    total_previews: int
    total_offline_saves: int
    unique_downloaders: int
    top_materials: List[TopMaterialStat] = Field(default_factory=list)
    recent_downloads: List[RecentDownloadEvent] = Field(default_factory=list)
