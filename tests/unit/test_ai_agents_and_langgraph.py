"""Unit & pipeline tests for the 4 LangGraph AI agents and anti-fabrication validators."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from ai_engine.graph.orchestrator import run_full_student_analysis
from ai_engine.schemas.agent_inputs import (
    AcademicCourseInput,
    CareerCandidateInput,
    GapMetricInput,
    ResourceCandidateInput,
    SkillSnapshotInput,
    StudentAnalysisInput,
)
from ai_engine.schemas.agent_outputs import validate_no_hallucinated_ids


def _sample_input() -> StudentAnalysisInput:
    return StudentAnalysisInput(
        student_id="stu-1",
        student_name="Test Student",
        major="Computer Science",
        cgpa=8.5,
        interests=["AI", "Backend"],
        career_goal="AI/ML Engineer",
        skills=[
            SkillSnapshotInput(
                skill_id="sk-py",
                skill_name="Python",
                category="Programming",
                combined_score=85.0,
                source="assessment",
            ),
            SkillSnapshotInput(
                skill_id="sk-ml",
                skill_name="Machine Learning",
                category="AI",
                combined_score=55.0,
                source="self",
            ),
        ],
        academics=[
            AcademicCourseInput(
                course_code="CS401",
                course_name="Machine Learning",
                semester="Sem 6",
                grade="A",
                score_percent=88.0,
            )
        ],
        career_candidates=[
            CareerCandidateInput(
                career_id="car-ai",
                career_title="AI/ML Engineer",
                domain="AI",
                description="Build ML models",
                readiness_score=78.0,
                semantic_fit_score=84.0,
                combined_match_score=79.5,
                gaps=[
                    GapMetricInput(
                        skill_id="sk-ml",
                        skill_name="Machine Learning",
                        category="AI",
                        current_score=55.0,
                        required_score=85.0,
                        gap_points=30.0,
                        severity="critical",
                    )
                ],
            )
        ],
        resource_candidates=[
            ResourceCandidateInput(
                resource_id="res-ml-1",
                title="ML Specialization",
                resource_type="course",
                provider="DeepLearning.AI",
                difficulty="intermediate",
                duration_hours=30,
                description="Learn ML fundamentals",
                target_skills=["Machine Learning"],
            )
        ],
    )


def test_id_grounding_validator():
    assert validate_no_hallucinated_ids({"a", "b"}, ["a", "b"]) is True
    assert validate_no_hallucinated_ids({"a", "b"}, ["a", "fake-id"]) is False


@pytest.mark.asyncio
async def test_langgraph_pipeline_with_mocked_llm_anti_fabrication():
    inp = _sample_input()

    # Mock LLM returning valid JSON plus one fabricated resource ID to verify grounding strips it
    mock_responses = [
        # 1. Skill Analysis
        json.dumps({
            "executive_summary": "Strong Python foundation with clear ML growth opportunity.",
            "overall_readiness_label": "Proficient",
            "top_strengths": [{"skill_id": "sk-py", "skill_name": "Python", "score": 99.0, "observation": "Verified strength."}],
            "weak_areas": [{"skill_id": "sk-ml", "skill_name": "Machine Learning", "score": 55.0, "observation": "Needs practice."}],
            "academic_alignment_note": "Strong CS401 grade supports AI career.",
        }),
        # 2. Career Rec
        json.dumps({
            "primary_recommendation_id": "car-ai",
            "recommended_careers": [
                {
                    "career_id": "car-ai",
                    "career_title": "AI/ML Engineer",
                    "match_percent": 99.9,  # Should be overwritten by deterministic 79.5
                    "fit_rationale": "Strong Python and interest alignment.",
                    "next_milestone": "Raise ML proficiency.",
                },
                {
                    "career_id": "hallucinated-career",
                    "career_title": "Fake Career",
                    "match_percent": 95.0,
                    "fit_rationale": "Should be dropped.",
                    "next_milestone": "Not applicable",
                },
            ],
        }),
        # 3. Skill Gap
        json.dumps({
            "target_career_id": "car-ai",
            "target_career_title": "AI/ML Engineer",
            "immediate_focus_summary": "Prioritize Machine Learning.",
            "prioritized_gaps": [
                {
                    "skill_id": "sk-ml",
                    "skill_name": "Machine Learning",
                    "current_score": 55.0,
                    "required_score": 85.0,
                    "gap_points": 30.0,
                    "severity": "critical",
                    "action_advice": "Complete supervised learning projects.",
                }
            ],
        }),
        # 4. Personalized Learning
        json.dumps({
            "roadmap_title": "8-Week AI Engineer Plan",
            "total_weeks": 8,
            "study_strategy_tip": "Study 6 hours weekly and test after each module.",
            "roadmap_steps": [
                {
                    "week_number": 1,
                    "phase_title": "Weeks 1-2: Core ML",
                    "resource_id": "res-ml-1",
                    "resource_title": "Wrong Title Should Be Grounded",
                    "resource_type": "course",
                    "rationale": "Closes critical ML gap.",
                },
                {
                    "week_number": 3,
                    "phase_title": "Fake Step",
                    "resource_id": "hallucinated-res",
                    "resource_title": "Hallucinated Course",
                    "resource_type": "course",
                    "rationale": "Should be stripped.",
                },
            ],
        }),
    ]

    class FakeMsg:
        def __init__(self, content):
            self.content = content

    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(side_effect=[FakeMsg(r) for r in mock_responses])

    with patch("ai_engine.agents.base.build_ollama_llm", return_value=mock_llm):
        result = await run_full_student_analysis(inp)

    assert result["warnings"] == []
    # Score was grounded back to deterministic 85.0 (not LLM's 99.0)
    assert result["skill_analysis"].top_strengths[0].score == 85.0
    # Hallucinated career was stripped and match_percent grounded to 79.5
    assert len(result["career_recommendations"].recommended_careers) == 1
    assert result["career_recommendations"].recommended_careers[0].match_percent == 79.5
    # Hallucinated resource was stripped and title grounded to DB title
    assert len(result["learning_plan"].roadmap_steps) == 1
    assert result["learning_plan"].roadmap_steps[0].resource_title == "ML Specialization"


@pytest.mark.asyncio
async def test_langgraph_graceful_fallback_when_ollama_offline():
    inp = _sample_input()
    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(side_effect=ConnectionError("Ollama offline"))

    with patch("ai_engine.agents.base.build_ollama_llm", return_value=mock_llm):
        result = await run_full_student_analysis(inp)

    assert len(result["warnings"]) == 4
    assert result["skill_analysis"] is not None
    assert result["career_recommendations"].primary_recommendation_id == "car-ai"
    assert result["skill_gaps"].target_career_id == "car-ai"
    assert result["learning_plan"].roadmap_steps[0].resource_id == "res-ml-1"
