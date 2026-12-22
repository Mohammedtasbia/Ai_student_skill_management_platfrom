"""Unit tests for deterministic skill gap scoring."""

from types import SimpleNamespace
from backend.app.agents.workflow import compute_skill_gap_rows


def test_compute_skill_gap_rows_priorities():
    reqs = [
        SimpleNamespace(skill=SimpleNamespace(name="Python"), required_level=85, importance_weight=1.2),
        SimpleNamespace(skill=SimpleNamespace(name="Cloud & Docker"), required_level=80, importance_weight=1.0),
        SimpleNamespace(skill=SimpleNamespace(name="Data Science"), required_level=90, importance_weight=1.2),
    ]
    levels = {"Python": 90, "Data Science": 60}

    gaps = compute_skill_gap_rows(levels, reqs)
    assert len(gaps) == 3
    assert gaps[0]["skill_name"] == "Cloud & Docker"
    assert gaps[0]["status"] == "missing"
    assert gaps[0]["gap_score"] == -80
    assert gaps[1]["skill_name"] == "Data Science"
    assert gaps[1]["status"] == "weak"
    assert gaps[1]["gap_score"] == -30
    assert gaps[2]["skill_name"] == "Python"
    assert gaps[2]["status"] == "proficient"
    assert gaps[2]["gap_score"] == 5
