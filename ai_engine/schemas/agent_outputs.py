"""Strict Pydantic JSON output schemas and anti-fabrication validators for all 4 AI agents."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SkillHighlight(BaseModel):
    skill_id: str
    skill_name: str
    score: float
    observation: str


class SkillAnalysisOutput(BaseModel):
    executive_summary: str = Field(min_length=10, max_length=600)
    overall_readiness_label: Literal["Developing", "Competent", "Proficient", "Advanced"]
    top_strengths: List[SkillHighlight] = Field(default_factory=list)
    weak_areas: List[SkillHighlight] = Field(default_factory=list)
    academic_alignment_note: str = Field(min_length=5, max_length=400)


class RecommendedCareerItem(BaseModel):
    career_id: str
    career_title: str
    match_percent: float = Field(ge=0.0, le=100.0)
    fit_rationale: str = Field(min_length=10, max_length=500)
    next_milestone: str = Field(min_length=5, max_length=300)


class CareerRecommendationOutput(BaseModel):
    primary_recommendation_id: str
    recommended_careers: List[RecommendedCareerItem] = Field(min_length=1)


class PrioritizedGapItem(BaseModel):
    skill_id: str
    skill_name: str
    current_score: float
    required_score: float
    gap_points: float
    severity: Literal["met", "minor", "moderate", "critical"]
    action_advice: str = Field(min_length=5, max_length=350)


class SkillGapOutput(BaseModel):
    target_career_id: str
    target_career_title: str
    immediate_focus_summary: str = Field(min_length=10, max_length=500)
    prioritized_gaps: List[PrioritizedGapItem] = Field(default_factory=list)


class RoadmapStepOutput(BaseModel):
    week_number: int = Field(ge=1, le=16)
    phase_title: str = Field(min_length=3, max_length=160)
    resource_id: Optional[str] = None
    resource_title: Optional[str] = ""
    resource_type: Optional[str] = ""
    rationale: str = Field(min_length=5, max_length=400)


class PersonalizedLearningOutput(BaseModel):
    roadmap_title: str = Field(min_length=5, max_length=220)
    total_weeks: int = Field(ge=2, le=16, default=8)
    study_strategy_tip: str = Field(min_length=10, max_length=400)
    roadmap_steps: List[RoadmapStepOutput] = Field(default_factory=list)


def validate_no_hallucinated_ids(
    allowed_ids: set[str],
    candidate_ids: List[str],
) -> bool:
    """Verify every ID returned by an AI agent exists in the database candidate set."""
    return all(cid in allowed_ids for cid in candidate_ids)
