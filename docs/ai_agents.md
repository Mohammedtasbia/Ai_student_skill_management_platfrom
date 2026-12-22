# AI Multi-Agent System Design

## Orchestration Flow (LangGraph)

```text
START -> skill_analysis -> career_recommendation -> skill_gap -> personalized_learning -> END
```

### The 4 Specialized Agents
1. **Skill Analysis Agent (`ai_engine/agents/skill_analysis_agent.py`)**: Synthesizes student skill scores, assessments, and academic records into `SkillAnalysisOutput` (`executive_summary`, `overall_readiness_label`, `top_strengths`, `weak_areas`, `academic_alignment_note`).
2. **Career Recommendation Agent (`ai_engine/agents/career_rec_agent.py`)**: Evaluates pre-scored career candidates from PostgreSQL and produces `CareerRecommendationOutput` with grounded `career_id` values and exact deterministic `match_percent` scores.
3. **Skill Gap Analysis Agent (`ai_engine/agents/skill_gap_agent.py`)**: Explains prioritized gaps against the target career benchmark (`SkillGapOutput`) with actionable study advice.
4. **Personalized Learning Agent (`ai_engine/agents/personalized_learning_agent.py`)**: Builds an 8-week phased roadmap (`PersonalizedLearningOutput`) referencing ONLY curated `resource_id` values retrieved from the `learning_resources` table.

### Anti-Fabrication & Error Handling
- Every agent forces JSON mode (`format="json"`) and validates outputs with Pydantic v2.
- Post-validation strips any `skill_id`, `career_id`, or `resource_id` not present in the database candidate payload and overwrites numeric scores with deterministic backend numbers.
- If Ollama is unreachable or returns malformed JSON, each node degrades cleanly to a deterministic grounded fallback and records a warning in `AIAnalysisRun.error_message`.
