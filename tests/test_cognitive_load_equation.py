"""The orchestrator's per-turn cognitive-load equation: CL = b0 + b1*G + b2*(1 - A) + b4*Q + b5*T, bounded to [0, 10]."""

import asyncio
from unittest.mock import MagicMock

import pytest

from src.core.agent_orchestrator_mcp import InteractionType, LEAOrchestratorMCP, MotivationState


def cognitive_load(*, difficulty=0.4, accuracy=0.5, session_interactions=10, lifetime_interactions=0, task_type=0.0):
    """CL for one turn, with every collaborator except the equation itself stubbed out."""
    orch = LEAOrchestratorMCP.__new__(LEAOrchestratorMCP)
    orch.cl_params = {"beta_0": 0.5, "beta_1": 1.0, "beta_2": 4.5, "beta_4": 0.1, "beta_5": 1.0}

    async def current_difficulty(course, session_context):
        return difficulty

    orch._get_current_difficulty_mcp = current_difficulty
    orch._classify_task_type = lambda interaction_type, text: task_type
    orch._calculate_motivation_from_mastery = lambda mastery: 0.5
    orch._determine_scaffolding_level = lambda cl, accuracy_: "medium"
    orch._assess_session_quality = lambda *args: "good"
    state = asyncio.run(orch._calculate_enhanced_cognitive_state(
        "student", "DEMO101", "answer", InteractionType.QUIZ_ANSWER, {"interaction_count": session_interactions},
        {"go_masteries": {"GO_1": accuracy}, "total_interactions": lifetime_interactions},
        MotivationState.MOTIVATION_PLATEAU, MagicMock()))
    return state.cognitive_load


def test_equation_matches_the_paper():
    # Q = 10 interactions in the session:  0.5 + 1.0*0.4 + 4.5*(1 - 0.5) + 0.1*10 + 1.0*0 = 4.15
    assert cognitive_load() == pytest.approx(4.15)


def test_each_interaction_adds_beta4():
    assert cognitive_load(session_interactions=20) - cognitive_load(session_interactions=10) == pytest.approx(1.0)


def test_task_type_adds_beta5():
    assert cognitive_load(task_type=1.0) - cognitive_load(task_type=0.0) == pytest.approx(1.0)


def test_cl_is_bounded_to_zero_to_ten():
    assert cognitive_load(session_interactions=500, accuracy=0.0, task_type=1.0) == 10.0
    assert 0.0 <= cognitive_load(difficulty=0.0, accuracy=1.0, session_interactions=0) <= 10.0


def test_q_is_the_session_count_not_lifetime():
    # A returning learner with 5,000 past interactions gets the same CL as a new one at the same point in the session
    assert cognitive_load(lifetime_interactions=5000) == pytest.approx(cognitive_load(lifetime_interactions=0))
    assert cognitive_load(lifetime_interactions=5000) < 10.0


def test_missing_session_count_counts_as_first_interaction():
    # Q is at least 1; 0.5 + 0.4 + 4.5*0.5 + 0.1*1 + 0 = 3.25
    assert cognitive_load(session_interactions=0) == pytest.approx(3.25)
