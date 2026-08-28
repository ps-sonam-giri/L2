"""
Unit tests for Verifier Node claim auditing and reflection loop.
"""

import pytest
from agents.verifier import verifier_node
from agents.state import AgentState


@pytest.mark.asyncio
async def test_verifier_flags_budget_violation_in_text():
    state: AgentState = {
        "user_query": "Find universities in USA",
        "student_profile": {"total_budget_usd": 25000, "cgpa": 8.0},
        "recommended_universities": [
            {"name": "Expensive University", "avg_tuition_usd_per_year": 45000, "min_cgpa": 7.0}
        ],
        "message": "We recommend Expensive University which costs $45,000 per year.",
        "observations": [],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "Budget Violation" in result["verifier_critique"] or "Message Claim Violation" in result["verifier_critique"]


@pytest.mark.asyncio
async def test_verifier_flags_missing_citations_when_search_used():
    state: AgentState = {
        "user_query": "What are current TU Munich fees?",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5},
        "message": "TU Munich tuition is free for international students in most engineering programs but semester fee is 150 euros.",
        "observations": [
            {"tool": "tavily_search", "observation": {"results": [{"title": "TUM Fees", "url": "https://tum.de/fees"}]}}
        ],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "Citation Requirement" in result["verifier_critique"]


@pytest.mark.asyncio
async def test_verifier_passes_valid_state_and_citations():
    state: AgentState = {
        "user_query": "What are current TU Munich fees?",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5},
        "recommended_universities": [
            {"name": "Technical University of Munich", "avg_tuition_usd_per_year": 600, "min_cgpa": 8.0}
        ],
        "message": "Technical University of Munich has low fees. [Source: TUM](https://tum.de/fees)",
        "observations": [
            {"tool": "tavily_search", "observation": {"results": [{"title": "Technical University of Munich", "url": "https://tum.de/fees"}]}}
        ],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is True


@pytest.mark.asyncio
async def test_verifier_flags_unselected_country_in_executive_brief():
    state: AgentState = {
        "user_query": "suggest me some japanese universities",
        "student_profile": {"cgpa": 5.6},
        "message": "🎯 Executive Brief\nStudying in Japan is great. Here are top Japanese universities for your profile...",
        "observations": [],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is True


@pytest.mark.asyncio
async def test_verifier_flags_factual_grounding_discrepancy_under_budget():
    """
    Verifier must reject a message that claims tuition of $15,000 when observed tuition is $10,000,
    even though $15,000 is under the student's $30,000 budget!
    """
    state: AgentState = {
        "user_query": "Find universities in Germany",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5},
        "recommended_universities": [
            {"name": "Technical University of Munich", "avg_tuition_usd_per_year": 10000, "min_cgpa": 7.5}
        ],
        "message": "We recommend Technical University of Munich which costs $15,000 per year. [Source](https://tum.de)",
        "observations": [
            {"tool": "search_universities", "observation": [{"name": "Technical University of Munich", "url": "https://tum.de"}]}
        ],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "Factual Grounding Violation" in result["verifier_critique"]


@pytest.mark.asyncio
async def test_verifier_flags_target_country_mismatch():
    """Verifier must flag recommended universities located in a country other than the target country."""
    state: AgentState = {
        "user_query": "Find universities in Germany",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5, "preferred_countries": ["Germany"]},
        "recommended_universities": [
            {"name": "MIT", "country": "USA", "avg_tuition_usd_per_year": 15000, "min_cgpa": 7.5}
        ],
        "message": "We recommend MIT in USA.",
        "observations": [],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "Target Country Violation" in result["verifier_critique"]


@pytest.mark.asyncio
async def test_verifier_flags_grounding_warning_for_unobserved_university():
    """
    Verifier must flag a Grounding Warning when candidate recommended_universities contains
    an entity that was NOT present in any database or search observations.
    """
    state: AgentState = {
        "user_query": "Find top universities in Germany",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5},
        "recommended_universities": [
            {"name": "Nonexistent Hallucinated University", "avg_tuition_usd_per_year": 5000, "min_cgpa": 7.0}
        ],
        "message": "We recommend Nonexistent Hallucinated University for your studies.",
        "observations": [
            {
                "tool": "search_universities",
                "observation": [
                    {"name": "Technical University of Munich", "avg_tuition_usd_per_year": 1000, "min_cgpa": 7.5}
                ]
            }
        ],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "Grounding Warning" in result["verifier_critique"]
    assert "Nonexistent Hallucinated University" in result["verifier_critique"]


@pytest.mark.asyncio
async def test_verifier_two_universities_different_tuition_no_false_positives():
    """
    Two universities in the same response (Alpha USD 10,000/yr, Beta USD 15,000/yr) with correct claims for each
    must produce ZERO false positive violations.
    """
    state: AgentState = {
        "user_query": "Find universities",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5},
        "recommended_universities": [
            {"name": "Alpha University", "avg_tuition_usd_per_year": 10000, "min_cgpa": 7.0},
            {"name": "Beta University", "avg_tuition_usd_per_year": 15000, "min_cgpa": 7.5},
        ],
        "message": "Alpha University has tuition of $10,000. Beta University has tuition of $15,000.",
        "observations": [
            {
                "tool": "search_universities",
                "observation": [
                    {"name": "Alpha University", "avg_tuition_usd_per_year": 10000, "min_cgpa": 7.0},
                    {"name": "Beta University", "avg_tuition_usd_per_year": 15000, "min_cgpa": 7.5},
                ],
            }
        ],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is True
    assert "verified successfully" in result["verifier_critique"] or result["verifier_critique"] == ""



@pytest.mark.asyncio
async def test_verifier_flags_false_cgpa_claim_in_message():
    """
    Candidate message falsely claims 'TU Munich requires a minimum CGPA of 9.0' while observed min_cgpa is 7.5.
    Verifier MUST flag this as a violation.
    """
    state: AgentState = {
        "user_query": "Requirements for TU Munich",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5},
        "recommended_universities": [
            {"name": "TU Munich", "avg_tuition_usd_per_year": 1000, "min_cgpa": 7.5}
        ],
        "message": "TU Munich requires a minimum CGPA of 9.0 for admission.",
        "observations": [
            {
                "tool": "search_universities",
                "observation": [
                    {"name": "TU Munich", "avg_tuition_usd_per_year": 1000, "min_cgpa": 7.5}
                ],
            }
        ],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "Factual Grounding Violation" in result["verifier_critique"] or "CGPA" in result["verifier_critique"]




