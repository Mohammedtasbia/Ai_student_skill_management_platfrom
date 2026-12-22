"""Career profiles and required skill benchmark models."""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from app.core.database import Base
from app.models.types import EmbeddingVector
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Career(Base):
    __tablename__ = "careers"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(160), unique=True, index=True, nullable=False)
    domain: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    salary_range: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    growth_outlook: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    embedding: Mapped[Optional[List[float]]] = mapped_column(EmbeddingVector(384), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )

    skill_requirements = relationship(
        "CareerSkillRequirement", back_populates="career", cascade="all, delete-orphan"
    )
    roadmaps = relationship("LearningRoadmap", back_populates="career")


class CareerSkillRequirement(Base):
    __tablename__ = "career_skill_requirements"
    __table_args__ = (UniqueConstraint("career_id", "skill_id", name="uq_career_skill"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    career_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("careers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    skill_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("skills.id", ondelete="CASCADE"), nullable=False, index=True
    )
    required_score: Mapped[float] = mapped_column(Float, nullable=False)
    importance_weight: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)

    career = relationship("Career", back_populates="skill_requirements")
    skill = relationship("Skill", back_populates="career_requirements")
