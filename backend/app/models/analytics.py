"""AI multi-agent analysis run history and platform activity logs."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from app.core.database import Base
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship


class AIAnalysisRun(Base):
    __tablename__ = "ai_analysis_runs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    target_career_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        Uuid, ForeignKey("careers.id", ondelete="SET NULL"), nullable=True
    )
    input_snapshot: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    skill_analysis_output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    career_rec_output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    gap_analysis_output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    learning_plan_output: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    model_name: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="completed", nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    student = relationship("StudentProfile", back_populates="analysis_runs")


class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    action_type: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(String(350), nullable=False)
    metadata_json: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    user = relationship("User", back_populates="activity_logs")
