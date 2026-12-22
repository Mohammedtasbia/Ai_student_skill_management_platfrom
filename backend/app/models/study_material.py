"""SQLAlchemy ORM models for PDF Study Material Management, Permissions, and Offline Downloads."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from app.core.database import Base
from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


class MaterialCategory(Base):
    __tablename__ = "material_categories"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    color_tag: Mapped[str] = mapped_column(String(32), default="cyan", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    materials = relationship("StudyMaterial", back_populates="category")


class MaterialSubject(Base):
    __tablename__ = "material_subjects"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(140), unique=True, nullable=False, index=True)
    code: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    semester_hint: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    materials = relationship("StudyMaterial", back_populates="subject")


class StudyMaterial(Base):
    __tablename__ = "study_materials"
    __table_args__ = (
        Index("ix_study_materials_published_semester", "is_published", "semester"),
        Index("ix_study_materials_subject_category", "subject_id", "category_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(220), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("material_subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    category_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("material_categories.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    topic: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    academic_year: Mapped[str] = mapped_column(String(32), default="2026-2027", nullable=False)
    semester: Mapped[str] = mapped_column(String(40), nullable=False, index=True)

    # Internal UUID storage names — raw filesystem paths are never returned by APIs
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_file_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    mime_type: Mapped[str] = mapped_column(String(100), default="application/pdf", nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    page_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    thumbnail_file_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    thumbnail_mime_type: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)

    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    uploaded_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    download_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    subject = relationship("MaterialSubject", back_populates="materials")
    category = relationship("MaterialCategory", back_populates="materials")
    uploader = relationship("User")
    permissions = relationship(
        "MaterialPermission",
        back_populates="material",
        cascade="all, delete-orphan",
    )
    downloads = relationship(
        "MaterialDownload",
        back_populates="material",
        cascade="all, delete-orphan",
        order_by="desc(MaterialDownload.downloaded_at)",
    )


class MaterialPermission(Base):
    __tablename__ = "material_permissions"
    __table_args__ = (
        Index("ix_material_permissions_mat_role", "material_id", "role"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    material_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    semester_filter: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    can_view: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    can_download: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    material = relationship("StudyMaterial", back_populates="permissions")


class MaterialDownload(Base):
    __tablename__ = "material_downloads"
    __table_args__ = (
        Index("ix_material_downloads_user_mat", "user_id", "material_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    material_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("study_materials.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_type: Mapped[str] = mapped_column(String(32), default="download", nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    device_info: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    downloaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False, index=True
    )

    material = relationship("StudyMaterial", back_populates="downloads")
    user = relationship("User")
