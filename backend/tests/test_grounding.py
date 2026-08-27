"""
Regression tests for Phase 4: Evidence-Only Faithfulness Evaluation.
"""

import pytest
from app.core.rag_evaluator import evaluate_answer_relevancy_and_faithfulness


def test_user_query_is_not_evidence():
    """
    User query containing $15,000 tuition MUST NOT be used to ground unverified claims in AI response!
    If no tool observations exist, faithfulness score must be low/zero.
    """
    res = evaluate_answer_relevancy_and_faithfulness(
        user_query="Can I get into Harvard if tuition is $15,000 and ranking is #1?",
        ai_response="Yes! Harvard tuition is $15,000 per year and QS ranking is #1.",
        search_context=[],  # NO tool observations
        student_profile={}
    )
    # Grounding score must NOT be padded by the user_query text itself!
    assert res["faithfulness"] < 0.50
    assert res["status"] in ["WARN", "FAIL"]


def test_tool_evidence_grounds_claim():
    res = evaluate_answer_relevancy_and_faithfulness(
        user_query="What is TU Munich tuition?",
        ai_response="TU Munich tuition is $10,000 per year.",
        search_context=["Technical University of Munich avg_tuition_usd_per_year: 10000.0"],
        student_profile={"cgpa": 8.5}
    )
    assert res["faithfulness"] >= 0.70
    assert res["status"] == "PASS"


def test_exact_numeric_matching_prevents_false_partial_matches():
    """
    15,000 claim MUST NOT match 115,000 observation.
    """
    res = evaluate_answer_relevancy_and_faithfulness(
        user_query="What is the tuition cost?",
        ai_response="The tuition cost is $15,000 per year.",
        search_context=["Expensive Uni tuition is $115,000 per year."],
        student_profile={}
    )
    # Exact numeric matching will fail because 15000 != 115000
    assert res["faithfulness"] < 0.50


def test_unsupported_claim_has_no_artificial_score_floor():
    res = evaluate_answer_relevancy_and_faithfulness(
        user_query="Suggest universities in Germany",
        ai_response="We guarantee 100% admission at Oxford for $500 with zero requirements.",
        search_context=["TUM tuition $1000"],
        student_profile={}
    )
    assert res["faithfulness"] < 0.50
    assert res["status"] == "FAIL"
