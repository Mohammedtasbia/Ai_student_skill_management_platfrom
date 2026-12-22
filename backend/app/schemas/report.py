"""Pydantic schemas for student/admin reports and platform analytics."""

import uuid
from typing import Any, Dict, List

from pydantic import BaseModel


class StudentReportSummary(BaseModel):
    student_name: str
    email: str
    is_demo: bool
    cgpa: float | None
    overall_skill_score: float
    assessments_completed: int
    assessments_passed: int
    roadmap_completion_percent: float
    skills: List[Dict[str, Any]]
    assessment_history: List[Dict[str, Any]]
    top_career_matches: List[Dict[str, Any]]


class AdminOverviewResponse(BaseModel):
    total_students: int
    real_students: int
    demo_students: int
    total_skills: int
    total_assessments: int
    total_assessment_attempts: int
    total_careers: int
    total_resources: int
    avg_student_skill_score: float
    avg_assessment_score: float


class AdminStudentListItem(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    academic_no: str | None = None
    expected_academic_no: str | None = None
    academic_no_verified: bool = False
    academic_no_locked: bool = False
    major: str | None
    cgpa: float | None
    career_goal: str | None
    is_active: bool
    is_demo: bool
    avg_skill_score: float
    assessments_completed: int


class AdminAnalyticsResponse(BaseModel):
    skill_averages: List[Dict[str, Any]]
    top_skill_gaps: List[Dict[str, Any]]
    career_interest_distribution: List[Dict[str, Any]]
    assessment_pass_rate: float
    resource_type_breakdown: List[Dict[str, Any]]
