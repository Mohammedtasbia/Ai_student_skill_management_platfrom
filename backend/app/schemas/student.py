"""Pydantic schemas for student profile, academic records, skills, and dashboard."""

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class StudentSkillItem(BaseModel):
    skill_id: uuid.UUID
    skill_name: str
    category: str
    self_rating: Optional[float] = Field(default=None, ge=0, le=100)
    assessed_score: Optional[float] = Field(default=None, ge=0, le=100)
    combined_score: float = Field(ge=0, le=100)
    source: str

    model_config = {"from_attributes": True}


class AcademicRecordCreate(BaseModel):
    course_code: str = Field(min_length=2, max_length=50)
    course_name: str = Field(min_length=2, max_length=200)
    semester: str = Field(min_length=1, max_length=50)
    grade: str = Field(min_length=1, max_length=10)
    credits: float = Field(default=3.0, ge=0.5, le=20.0)
    score_percent: float = Field(ge=0.0, le=100.0)


class AcademicRecordResponse(AcademicRecordCreate):
    id: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class ProjectItem(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    summary: str = Field(default="", max_length=500)


class CertificationItem(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    issuer: str = Field(default="", max_length=120)
    credential_url: str = Field(default="", max_length=500)
    file_name: str = Field(default="", max_length=200)
    stored_file: str = Field(default="", max_length=255)
    certificate_id: Optional[str] = None
    score_percent: Optional[float] = None
    issued_at: Optional[str] = None
    status: Optional[str] = None
    content_hash: Optional[str] = None
    document_hash: Optional[str] = None
    verification_url: Optional[str] = None


class ResumeSkillMatch(BaseModel):
    skill_id: str
    skill_name: str
    category: str = ""
    matched_keywords: List[str] = Field(default_factory=list)


class ResumeCareerRecommendation(BaseModel):
    career_id: str
    career_title: str
    domain: str
    match_score: float
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)


class ResumeCourseRecommendation(BaseModel):
    resource_id: str
    title: str
    resource_type: str
    provider: str
    difficulty: str
    duration_hours: int
    url: str
    youtube_url: Optional[str] = None
    theory_notes: Optional[str] = None
    matched_skills: List[str] = Field(default_factory=list)
    match_reason: str = ""


class ResumeAssessmentRecommendation(BaseModel):
    assessment_id: str
    title: str
    skill_name: str
    difficulty: str
    duration_minutes: int
    reason: str = ""


class ResumeCandidateInfo(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    links: List[str] = Field(default_factory=list)


class ResumeSectionCheck(BaseModel):
    section: str
    present: bool
    detail: str = ""


class ResumeExtraSection(BaseModel):
    heading: str
    items: List[str] = Field(default_factory=list)


class ResumeInsightsResponse(BaseModel):
    file_name: Optional[str] = None
    uploaded_at: Optional[datetime] = None
    summary: str = ""
    resume_objective: str = ""
    extracted_text_preview: str = ""
    extracted_text: str = ""
    candidate_info: ResumeCandidateInfo = Field(default_factory=ResumeCandidateInfo)
    completeness_score: int = 0
    section_checklist: List[ResumeSectionCheck] = Field(default_factory=list)
    strengths: List[str] = Field(default_factory=list)
    improvement_suggestions: List[str] = Field(default_factory=list)
    detected_skills: List[ResumeSkillMatch] = Field(default_factory=list)
    additional_skills: List[str] = Field(default_factory=list)
    detected_interests: List[str] = Field(default_factory=list)
    recommended_interests: List[str] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)
    experience: List[str] = Field(default_factory=list)
    extracted_projects: List[ProjectItem] = Field(default_factory=list)
    extracted_certifications: List[str] = Field(default_factory=list)
    other_sections: List[ResumeExtraSection] = Field(default_factory=list)
    suggested_career_goal: Optional[str] = None
    recommended_careers: List[ResumeCareerRecommendation] = Field(default_factory=list)
    recommended_assessments: List[ResumeAssessmentRecommendation] = Field(default_factory=list)
    recommended_courses: List[ResumeCourseRecommendation] = Field(default_factory=list)


class ResumeSyncRequest(BaseModel):
    sync_interests: bool = True
    sync_projects: bool = False
    sync_certifications: bool = False
    sync_career_goal: bool = True
    sync_bio: bool = False


def _normalize_certifications(value: Any) -> Any:
    if value is None:
        return None
    normalized = []
    for item in value:
        if isinstance(item, str):
            text = item.strip()
            if text:
                normalized.append({"title": text})
        elif isinstance(item, dict):
            normalized.append(item)
        else:
            normalized.append(item)
    return normalized


class StudentProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    academic_no: Optional[str] = Field(default=None, max_length=40)
    university: Optional[str] = Field(default=None, max_length=255)
    degree: Optional[str] = Field(default=None, max_length=150)
    major: Optional[str] = Field(default=None, max_length=150)
    graduation_year: Optional[int] = Field(default=None, ge=1990, le=2040)
    cgpa: Optional[float] = Field(default=None, ge=0.0, le=10.0)
    interests: Optional[List[str]] = None
    certifications: Optional[List[CertificationItem]] = None
    projects: Optional[List[ProjectItem]] = None
    career_goal: Optional[str] = Field(default=None, max_length=255)
    bio: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("certifications", mode="before")
    @classmethod
    def coerce_certifications(cls, value: Any) -> Any:
        return _normalize_certifications(value)


class StudentSkillRatingInput(BaseModel):
    skill_id: uuid.UUID
    self_rating: float = Field(ge=0.0, le=100.0)


class StudentSkillsBulkUpdate(BaseModel):
    skills: List[StudentSkillRatingInput]


class StudentProfileResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    is_demo: bool
    full_name: str
    academic_no: Optional[str] = None
    academic_no_verified: bool = False
    academic_no_locked: bool = False
    expected_academic_no_set: bool = False
    university: Optional[str]
    degree: Optional[str]
    major: Optional[str]
    graduation_year: Optional[int]
    cgpa: Optional[float]
    interests: List[str]
    certifications: List[CertificationItem] = Field(default_factory=list)
    projects: List[ProjectItem] = Field(default_factory=list)
    career_goal: Optional[str]
    bio: Optional[str]
    avatar_url: Optional[str]
    resume: Optional[ResumeInsightsResponse] = None
    updated_at: datetime
    skills: List[StudentSkillItem] = Field(default_factory=list)
    academic_records: List[AcademicRecordResponse] = Field(default_factory=list)

    @field_validator("certifications", mode="before")
    @classmethod
    def coerce_certifications(cls, value: Any) -> Any:
        return _normalize_certifications(value) or []


class ActivityItemResponse(BaseModel):
    id: uuid.UUID
    action_type: str
    description: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StudentDashboardResponse(BaseModel):
    student_name: str
    is_demo: bool
    career_goal: Optional[str]
    overall_skill_score: float
    completed_assessments: int
    active_goals: int
    roadmap_progress_percent: float
    skills_breakdown: List[StudentSkillItem]
    top_career_matches: List[Dict[str, Any]]
    latest_ai_insight: Optional[str]
    roadmap_preview: List[Dict[str, Any]]
    recent_activity: List[ActivityItemResponse]


class AcademicNoVerifyRequest(BaseModel):
    academic_no: str = Field(min_length=1, max_length=40)


class AcademicNoVerifyResponse(BaseModel):
    valid: bool
    verified: bool
    academic_no: str
    message: str
