"""LangGraph shared state definition for the 4-agent student analysis workflow."""

from typing import List, Optional, TypedDict

from ai_engine.schemas.agent_inputs import StudentAnalysisInput
from ai_engine.schemas.agent_outputs import (
    CareerRecommendationOutput,
    PersonalizedLearningOutput,
    SkillAnalysisOutput,
    SkillGapOutput,
)


class StudentAnalysisState(TypedDict, total=False):
    input_data: StudentAnalysisInput
    skill_analysis: Optional[SkillAnalysisOutput]
    career_recommendations: Optional[CareerRecommendationOutput]
    skill_gaps: Optional[SkillGapOutput]
    learning_plan: Optional[PersonalizedLearningOutput]
    warnings: List[str]
