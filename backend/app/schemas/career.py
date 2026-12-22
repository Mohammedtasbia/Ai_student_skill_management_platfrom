"""Pydantic schemas for careers, gap analysis, AI analysis runs, roadmaps, and reports."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class CareerSkillReqItem(BaseModel):
    skill_id: uuid.UUID
    skill_name: str
    required_score: float
    importance_weight: float


class CareerSkillReqInput(BaseModel):
    skill_id: uuid.UUID
    required_score: float = Field(ge=0, le=100)
    importance_weight: float = Field(default=1.0, gt=0, le=5.0)


class CareerCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    domain: str = Field(min_length=2, max_length=120)
    description: str = Field(min_length=10)
    salary_range: Optional[str] = None
    growth_outlook: Optional[str] = None
    is_active: bool = True
    requirements: List[CareerSkillReqInput] = Field(default_factory=list)


class CareerResponse(BaseModel):
    id: uuid.UUID
    title: str
    domain: str
    description: str
    salary_range: Optional[str]
    growth_outlook: Optional[str]
    is_active: bool
    requirements: List[CareerSkillReqItem] = Field(default_factory=list)


class SkillGapItemResponse(BaseModel):
    skill_id: uuid.UUID
    skill_name: str
    category: str
    current_score: float
    required_score: float
    gap_points: float
    severity: Literal["met", "minor", "moderate", "critical"]
    importance_weight: float


class CareerGapResponse(BaseModel):
    career_id: uuid.UUID
    career_title: str
    domain: str
    readiness_score: float
    semantic_fit_score: float
    combined_match_score: float
    gaps: List[SkillGapItemResponse]


class AIAnalyzeRequest(BaseModel):
    target_career_id: Optional[uuid.UUID] = None


class AIAnalysisRunResponse(BaseModel):
    id: uuid.UUID
    target_career_id: Optional[uuid.UUID]
    model_name: str
    status: str
    error_message: Optional[str]
    skill_analysis_output: Optional[Dict[str, Any]]
    career_rec_output: Optional[Dict[str, Any]]
    gap_analysis_output: Optional[Dict[str, Any]]
    learning_plan_output: Optional[Dict[str, Any]]
    created_at: datetime

    model_config = {"from_attributes": True}


class LearningResourceInput(BaseModel):
    title: str = Field(min_length=2, max_length=220)
    resource_type: Literal["course", "project", "certification", "article"]
    provider: str = Field(min_length=2, max_length=120)
    url: str = Field(min_length=5, max_length=500)
    youtube_url: Optional[str] = Field(default=None, max_length=500)
    difficulty: str = "intermediate"
    duration_hours: int = Field(default=10, ge=1, le=500)
    description: str = Field(min_length=10)
    theory_notes: Optional[str] = None
    is_active: bool = True
    skill_ids: List[uuid.UUID] = Field(default_factory=list)


class LearningResourceResponse(BaseModel):
    id: uuid.UUID
    title: str
    resource_type: str
    provider: str
    url: str
    youtube_url: Optional[str] = None
    difficulty: str
    duration_hours: int
    description: str
    theory_notes: Optional[str] = None
    is_active: bool
    skill_names: List[str] = Field(default_factory=list)


class RoadmapItemResponse(BaseModel):
    id: uuid.UUID
    resource_id: Optional[uuid.UUID]
    resource_title: Optional[str]
    resource_type: Optional[str]
    resource_url: Optional[str]
    youtube_url: Optional[str] = None
    theory_notes: Optional[str] = None
    provider: Optional[str]
    duration_hours: Optional[int]
    week_number: int
    phase_title: str
    rationale: str
    status: str
    progress_percent: int
    completed_at: Optional[datetime]


class RoadmapResponse(BaseModel):
    id: uuid.UUID
    career_id: Optional[uuid.UUID]
    career_title: Optional[str]
    title: str
    total_weeks: int
    status: str
    completion_percent: float
    created_at: datetime
    items: List[RoadmapItemResponse]


class RoadmapItemUpdate(BaseModel):
    status: Literal["pending", "in_progress", "completed"]
    progress_percent: int = Field(ge=0, le=100)


class LearningGoalCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    target_date: Optional[str] = None
    priority: Literal["low", "medium", "high"] = "medium"


class LearningGoalUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=200)
    target_date: Optional[str] = None
    priority: Optional[Literal["low", "medium", "high"]] = None
    status: Optional[Literal["active", "completed"]] = None
    progress_percent: Optional[int] = Field(default=None, ge=0, le=100)


class LearningGoalResponse(BaseModel):
    id: uuid.UUID
    title: str
    target_date: Optional[str]
    priority: str = "medium"
    status: str
    progress_percent: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class ProgressTrendPoint(BaseModel):
    label: str
    source: Literal["assessment", "goal", "roadmap"]
    score: float
    assessment_score: Optional[float] = None
    goal_progress: Optional[float] = None
    benchmark: float = 70.0
    date: Optional[str] = None


class ProgressOverviewResponse(BaseModel):
    total_goals: int
    completed_goals: int
    active_goals: int
    avg_goal_progress: float
    total_assessments: int
    passed_assessments: int
    avg_assessment_score: float
    roadmap_completion_percent: float
    trend_points: List[ProgressTrendPoint] = Field(default_factory=list)
