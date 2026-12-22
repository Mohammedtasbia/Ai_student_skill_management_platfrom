"""Unit tests for deterministic skill blending and career gap calculations."""

import uuid
from types import SimpleNamespace

from app.services.gap_calculator_service import (
    classify_gap_severity,
    compute_career_gap_from_records,
    cosine_similarity,
)
from app.services.student_service import compute_combined_skill_score


def test_combined_skill_score_weighting():
    score, source = compute_combined_skill_score(60.0, 80.0)
    assert score == 75.0  # 0.75 * 80 + 0.25 * 60
    assert source == "assessment"

    score_self, src_self = compute_combined_skill_score(70.0, None)
    assert score_self == 70.0
    assert src_self == "self"


def test_gap_severity_thresholds():
    assert classify_gap_severity(0) == "met"
    assert classify_gap_severity(10) == "minor"
    assert classify_gap_severity(20) == "moderate"
    assert classify_gap_severity(35) == "critical"


def test_compute_career_gap_deterministic():
    s1 = uuid.uuid4()
    s2 = uuid.uuid4()
    career = SimpleNamespace(
        id=uuid.uuid4(),
        title="AI Engineer",
        domain="AI",
        skill_requirements=[
            SimpleNamespace(
                skill_id=s1,
                required_score=80.0,
                importance_weight=2.0,
                skill=SimpleNamespace(name="Python", category="Programming"),
            ),
            SimpleNamespace(
                skill_id=s2,
                required_score=80.0,
                importance_weight=1.0,
                skill=SimpleNamespace(name="ML", category="AI"),
            ),
        ],
    )
    resp = compute_career_gap_from_records(career, {s1: 80.0, s2: 40.0}, semantic_fit_score=80.0)
    assert resp.readiness_score == 83.3  # (1.0*2 + 0.5*1)/3 = 83.3%
    assert resp.gaps[0].skill_name == "ML"
    assert resp.gaps[0].gap_points == 40.0
    assert resp.gaps[0].severity == "critical"


def test_cosine_similarity_bounds():
    assert cosine_similarity([1.0, 0.0], [1.0, 0.0]) == 100.0
    assert cosine_similarity([1.0, 0.0], [0.0, 1.0]) == 0.0
    assert cosine_similarity(None, [1.0]) == 50.0
