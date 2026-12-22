"""Pydantic schemas for skills, assessments, careers, roadmaps, reports, and admin."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class SkillBase(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=100)
    description: Optional[str] = None
    is_active: bool = True


class SkillCreate(SkillBase):
    pass


class SkillUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    category: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = None
    is_active: Optional[bool] = None


class SkillResponse(SkillBase):
    id: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class QuestionPublicResponse(BaseModel):
    id: uuid.UUID
    question_text: str
    question_type: str
    module_number: int = 1
    options: List[str]
    weight: float

    model_config = {"from_attributes": True}


class QuestionAdminCreate(BaseModel):
    question_text: str = Field(min_length=5)
    question_type: str = "mcq"
    module_number: int = Field(default=1, ge=1, le=2)
    options: List[str] = Field(min_length=2)
    correct_answer: str
    explanation: Optional[str] = None
    weight: float = Field(default=1.0, gt=0)


class EarnedCertificateSummary(BaseModel):
    title: str
    issuer: str
    certificate_id: str
    score_percent: float
    issued_at: str
    file_name: str
    stored_file: str
    status: str = "valid"
    content_hash: Optional[str] = None
    document_hash: Optional[str] = None
    verification_url: Optional[str] = None


class AssessmentSummaryResponse(BaseModel):
    id: uuid.UUID
    skill_id: uuid.UUID
    skill_name: str
    title: str
    description: Optional[str]
    difficulty: str
    duration_minutes: int
    passing_score: float
    question_count: int
    total_modules: int = 1
    module_1_question_count: int = 0
    module_2_question_count: int = 0
    module_1_passed: bool = False
    module_2_unlocked: bool = False
    module_2_passed: bool = False
    module_1_best_score: Optional[float] = None
    module_2_best_score: Optional[float] = None
    certificate_earned: bool = False
    certificate_id: Optional[str] = None
    certificate_stored_file: Optional[str] = None
    is_published: bool


class AssessmentDetailResponse(AssessmentSummaryResponse):
    module_number: int = 1
    module_title: str = "Module 1"
    questions: List[QuestionPublicResponse]


class AssessmentSubmitRequest(BaseModel):
    answers: Dict[str, str]  # question_id -> selected answer
    module_number: int = Field(default=1, ge=1, le=2)
    proctor_violations: int = Field(default=0, ge=0, le=100)
    proctor_events: List[Dict[str, Any]] = Field(default_factory=list)
    camera_enabled: bool = False


class QuestionResultItem(BaseModel):
    question_id: uuid.UUID
    question_text: str
    selected_answer: Optional[str]
    correct_answer: str
    is_correct: bool
    explanation: Optional[str]


class AssessmentAttemptResponse(BaseModel):
    id: uuid.UUID
    assessment_id: uuid.UUID
    assessment_title: str
    skill_name: str
    module_number: int = 1
    score_percent: float
    passed: bool
    integrity_status: str = "clean"
    proctor_violations: int = 0
    next_module_unlocked: bool = False
    certificate: Optional[EarnedCertificateSummary] = None
    completed_at: datetime
    question_results: List[QuestionResultItem] = Field(default_factory=list)


class AssessmentAdminCreate(BaseModel):
    skill_id: uuid.UUID
    title: str = Field(min_length=3, max_length=200)
    description: Optional[str] = None
    difficulty: str = "intermediate"
    duration_minutes: int = Field(default=15, ge=5, le=180)
    passing_score: float = Field(default=60.0, ge=0, le=100)
    is_published: bool = True
    questions: List[QuestionAdminCreate] = Field(default_factory=list)
