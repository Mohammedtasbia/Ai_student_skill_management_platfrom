"""Strict Pydantic input contracts for the LangGraph multi-agent workflow."""

from typing import List, Optional

from pydantic import BaseModel, Field


class SkillSnapshotInput(BaseModel):
    skill_id: str
    skill_name: str
    category: str
    self_rating: Optional[float] = None
    assessed_score: Optional[float] = None
    combined_score: float
    source: str


class AcademicCourseInput(BaseModel):
    course_code: str
    course_name: str
    semester: str
    grade: str
    score_percent: float


class GapMetricInput(BaseModel):
    skill_id: str
    skill_name: str
    category: str
    current_score: float
    required_score: float
    gap_points: float
    severity: str


class CareerCandidateInput(BaseModel):
    career_id: str
    career_title: str
    domain: str
    description: str
    readiness_score: float
    semantic_fit_score: float
    combined_match_score: float
    gaps: List[GapMetricInput]


class ResourceCandidateInput(BaseModel):
    resource_id: str
    title: str
    resource_type: str
    provider: str
    difficulty: str
    duration_hours: int
    description: str
    target_skills: List[str] = Field(default_factory=list)


class StudentAnalysisInput(BaseModel):
    student_id: str
    student_name: str
    major: Optional[str] = None
    cgpa: Optional[float] = None
    interests: List[str] = Field(default_factory=list)
    career_goal: Optional[str] = None
    resume_summary: Optional[str] = None
    resume_skills: List[str] = Field(default_factory=list)
    target_career_id: Optional[str] = None
    skills: List[SkillSnapshotInput] = Field(default_factory=list)
    academics: List[AcademicCourseInput] = Field(default_factory=list)
    career_candidates: List[CareerCandidateInput] = Field(default_factory=list)
    resource_candidates: List[ResourceCandidateInput] = Field(default_factory=list)
