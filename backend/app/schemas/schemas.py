"""Pydantic v2 request and response schemas for all 8 platform modules."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Module 1: Auth ---
class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)
    degree: str = Field(default="B.Tech Computer Science", max_length=120)
    target_career_role: str = Field(default="Data Scientist", max_length=150)


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Module 2: Student Profile & Skills ---
class ProjectItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    description: str = ""
    tech_stack: list[str] = Field(default_factory=list)


class StudentProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=30)
    location: str | None = Field(default=None, max_length=120)
    university: str | None = Field(default=None, max_length=180)
    degree: str | None = Field(default=None, max_length=120)
    semester: str | None = Field(default=None, max_length=40)
    cgpa: float | None = Field(default=None, ge=0.0, le=10.0)
    bio: str | None = None
    certifications: list[str] | None = None
    projects: list[ProjectItem] | None = None
    interests: list[str] | None = None
    target_career_role: str | None = Field(default=None, max_length=150)


class StudentSkillOut(BaseModel):
    id: int
    skill_id: int
    name: str
    skill_type: str
    category: str
    proficiency_level: int
    years_experience: float
    source: str


class StudentSkillCreate(BaseModel):
    skill_id: int | None = None
    skill_name: str | None = Field(default=None, max_length=120)
    skill_type: Literal["technical", "soft"] = "technical"
    category: str = "Core"
    proficiency_level: int = Field(..., ge=0, le=100)
    years_experience: float = Field(default=0.5, ge=0.0, le=20.0)


class StudentSkillUpdate(BaseModel):
    proficiency_level: int = Field(..., ge=0, le=100)
    years_experience: float | None = Field(default=None, ge=0.0, le=20.0)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    skill_type: Literal["technical", "soft"] | None = None


class SkillCatalogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    skill_type: str
    category: str
    description: str


class SkillCatalogCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    skill_type: Literal["technical", "soft"] = "technical"
    category: str = "Core"
    description: str = ""


class StudentProfileOut(BaseModel):
    user: UserOut
    phone: str
    location: str
    university: str
    degree: str
    semester: str
    cgpa: float
    bio: str
    certifications: list[str]
    projects: list[dict[str, Any]]
    interests: list[str]
    target_career_role: str
    completion_percentage: int
    overall_skill_score: float
    skills: list[StudentSkillOut]


# --- Module 3 & Assessments ---
class AssessmentQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill_id: int | None
    question_text: str
    options: list[str]
    difficulty: str
    weight: int


class AssessmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    category: str
    description: str
    duration_minutes: int
    is_active: bool
    question_count: int = 0


class AssessmentDetailOut(AssessmentOut):
    questions: list[AssessmentQuestionOut] = Field(default_factory=list)


class AssessmentSubmitRequest(BaseModel):
    answers: dict[int, int]  # {question_id: chosen_option_index}


class AssessmentResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    attempt_id: int
    assessment_id: int
    assessment_title: str
    total_questions: int
    correct_answers: int
    score_percentage: float
    skill_breakdown: dict[str, Any]
    strengths: list[str]
    weaknesses: list[str]
    ai_explanation: str
    created_at: datetime


class AdminAssessmentCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    category: str = Field(..., min_length=2, max_length=80)
    description: str = ""
    duration_minutes: int = Field(default=15, ge=5, le=180)


class AdminQuestionCreate(BaseModel):
    skill_id: int | None = None
    question_text: str = Field(..., min_length=5)
    options: list[str] = Field(..., min_length=2)
    correct_option_index: int = Field(..., ge=0)
    difficulty: str = "Intermediate"
    weight: int = Field(default=10, ge=1, le=50)


# --- Module 4 & 5: Skill Gap & Career Recommendations ---
class SkillGapOut(BaseModel):
    skill_name: str
    current_level: int
    required_level: int
    gap_score: int
    priority: str
    status: str


class CareerRecommendationOut(BaseModel):
    career_role_id: int
    title: str
    description: str
    industry: str
    avg_salary_range: str
    demand_level: str
    match_score: float
    skill_similarity: float
    interest_alignment: float
    rationale: str
    next_steps: list[str]
    required_skills: list[dict[str, Any]] = Field(default_factory=list)


class AdminCareerRoleCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=150)
    description: str = Field(..., min_length=5)
    industry: str = "Technology & AI"
    avg_salary_range: str = "$100,000 - $150,000"
    demand_level: str = "High"
    tags: list[str] = Field(default_factory=list)


class AdminCareerSkillRequirement(BaseModel):
    skill_id: int
    required_level: int = Field(..., ge=10, le=100)
    importance_weight: float = Field(default=1.0, ge=0.1, le=5.0)


# --- Module 6 & Learning Roadmap ---
class LearningResourceCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=200)
    provider: str = Field(..., min_length=2, max_length=120)
    skill_name: str = Field(..., min_length=1, max_length=120)
    resource_type: str = "Course"
    difficulty: str = "Intermediate"
    estimated_hours: int = Field(default=12, ge=1, le=200)
    url: str = ""


class LearningResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    provider: str
    skill_name: str
    resource_type: str
    difficulty: str
    estimated_hours: int
    url: str


class RoadmapTaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    skill_name: str
    title: str
    description: str
    priority: str
    estimated_weeks: int
    progress_percentage: int
    status: str
    order_index: int
    resource: LearningResourceOut | None = None


class RoadmapTaskProgressUpdate(BaseModel):
    progress_percentage: int = Field(..., ge=0, le=100)
    status: Literal["pending", "in_progress", "completed"] | None = None


class LearningRoadmapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    target_career_role: str
    title: str
    completion_percentage: float
    ai_summary: str
    tasks: list[RoadmapTaskOut]


# --- Module 8: Reports & Workflow ---
class ReportGenerateRequest(BaseModel):
    report_type: Literal[
        "comprehensive",
        "student_performance",
        "skill_analysis",
        "skill_gap",
        "career_recommendation",
        "learning_progress",
    ] = "comprehensive"


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    report_type: str
    title: str
    content_markdown: str
    metrics: dict[str, Any]
    created_at: datetime


class AgentRunRequest(BaseModel):
    target_career_role: str | None = Field(default=None, max_length=150)


class AgentWorkflowResponse(BaseModel):
    profile_completion: int
    profile_quality_feedback: str
    overall_skill_score: float
    strengths: list[str]
    weaknesses: list[str]
    skill_analysis_summary: str
    target_career_role: str
    skill_gaps: list[SkillGapOut]
    career_recommendations: list[CareerRecommendationOut]
    roadmap: LearningRoadmapOut
    progress_summary: str
    report: ReportOut
    agents_executed: list[str]


class AILogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int | None
    agent_name: str
    action: str
    output_summary: str
    latency_ms: int
    status: str
    created_at: datetime
