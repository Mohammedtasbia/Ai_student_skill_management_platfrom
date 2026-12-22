"""Student profile and academic records models."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from app.core.database import Base
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    academic_no: Mapped[Optional[str]] = mapped_column(
        String(40), unique=True, nullable=True, index=True
    )
    expected_academic_no: Mapped[Optional[str]] = mapped_column(
        String(40), nullable=True, index=True
    )
    academic_no_verified: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    academic_no_locked: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default="false", nullable=False
    )
    university: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    degree: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    major: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    graduation_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    cgpa: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    interests: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    certifications: Mapped[List[str]] = mapped_column(JSON, default=list, nullable=False)
    projects: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    career_goal: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    resume_file_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    resume_stored_file: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    resume_uploaded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resume_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    user = relationship("User", back_populates="student_profile")
    academic_records = relationship(
        "AcademicRecord", back_populates="student", cascade="all, delete-orphan"
    )
    student_skills = relationship(
        "StudentSkill", back_populates="student", cascade="all, delete-orphan"
    )
    assessment_attempts = relationship(
        "AssessmentAttempt", back_populates="student", cascade="all, delete-orphan"
    )
    analysis_runs = relationship(
        "AIAnalysisRun", back_populates="student", cascade="all, delete-orphan"
    )
    learning_roadmaps = relationship(
        "LearningRoadmap", back_populates="student", cascade="all, delete-orphan"
    )
    learning_goals = relationship(
        "LearningGoal", back_populates="student", cascade="all, delete-orphan"
    )
    learning_schedules = relationship(
        "LearningSchedule", back_populates="student", cascade="all, delete-orphan"
    )
    learning_activities = relationship(
        "LearningActivity", back_populates="student", cascade="all, delete-orphan"
    )
    notifications = relationship(
        "Notification", back_populates="student", cascade="all, delete-orphan"
    )
    weekly_reports = relationship(
        "WeeklyProgressReport", back_populates="student", cascade="all, delete-orphan"
    )
    notification_preference = relationship(
        "NotificationPreference", back_populates="student", uselist=False, cascade="all, delete-orphan"
    )
    recovery_plans = relationship(
        "RecoveryPlan", back_populates="student", cascade="all, delete-orphan"
    )


class AcademicRecord(Base):
    __tablename__ = "academic_records"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_code: Mapped[str] = mapped_column(String(50), nullable=False)
    course_name: Mapped[str] = mapped_column(String(200), nullable=False)
    semester: Mapped[str] = mapped_column(String(50), nullable=False)
    grade: Mapped[str] = mapped_column(String(10), nullable=False)
    credits: Mapped[float] = mapped_column(Float, default=3.0, nullable=False)
    score_percent: Mapped[float] = mapped_column(Float, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    student = relationship("StudentProfile", back_populates="academic_records")


class AcademicRollRegistry(Base):
    """Admin-managed roster of official Academic / Roll Numbers for verification."""

    __tablename__ = "academic_roll_registry"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    roll_no: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    student_email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    student_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, server_default="true", nullable=False
    )
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
