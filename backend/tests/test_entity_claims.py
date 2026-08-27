"""
Regression tests for Phase 3 & Phase 7: Entity-Linked Claim Verification.
"""

import pytest
from app.schemas.claim import Claim, verify_entity_claim, are_entities_matching
from agents.verifier import verifier_node
from agents.state import AgentState


def test_entity_name_matching():
    assert are_entities_matching("Technical University of Munich", "TU Munich") is True
    assert are_entities_matching("Harvard University", "Harvard") is True
    assert are_entities_matching("Stanford University", "MIT") is False


def test_single_university_verification_success():
    claim = Claim(entity="University A", field="tuition", value=10000.0, currency="USD", period="year")
    evidence = {"tuition": 10000.0, "tuition_currency": "USD", "tuition_period": "year"}
    res = verify_entity_claim(claim, evidence)
    assert res.status == "verified"


def test_two_universities_entity_isolation():
    # University A tuition = $10,000; University B tuition = $15,000
    evidence_uni_a = {"tuition": 10000.0}
    evidence_uni_b = {"tuition": 15000.0}

    # Claim for Uni A using Uni B's amount must contradict Uni A's evidence
    claim_a_wrong = Claim(entity="University A", field="tuition", value=15000.0, currency="USD", period="year")
    res = verify_entity_claim(claim_a_wrong, evidence_uni_a)
    assert res.status == "contradicted"


def test_unsupported_field_returns_not_supported():
    claim = Claim(entity="University A", field="unsupported_custom_field", value="abc")
    res = verify_entity_claim(claim, {"unsupported_custom_field": "abc"})
    assert res.status == "not_supported"


def test_missing_entity_evidence_returns_unsupported():
    claim = Claim(entity="Unknown Uni", field="tuition", value=10000.0)
    res = verify_entity_claim(claim, {})
    assert res.status == "unsupported"


@pytest.mark.asyncio
async def test_verifier_node_multi_university_claims():
    state: AgentState = {
        "user_query": "Compare TU Munich and LMU Munich",
        "student_profile": {"total_budget_usd": 30000, "cgpa": 8.5},
        "recommended_universities": [
            {"name": "Technical University of Munich", "avg_tuition_usd_per_year": 10000, "min_cgpa": 7.5},
            {"name": "Ludwig Maximilian University", "avg_tuition_usd_per_year": 12000, "min_cgpa": 7.5},
        ],
        "message": (
            "### 🎓 Comparison Table\n\n"
            "| University | Tuition | CGPA |\n"
            "| --- | --- | --- |\n"
            "| Technical University of Munich | $10,000/yr | 7.5 |\n"
            "| Ludwig Maximilian University | $12,000/yr | 7.5 |\n\n"
            "Both universities offer world-class programs. [Source](https://tum.de)"
        ),
        "observations": [
            {"tool": "search_universities", "observation": [
                {"name": "Technical University of Munich", "avg_tuition_usd_per_year": 10000, "min_cgpa": 7.5, "url": "https://tum.de"},
                {"name": "Ludwig Maximilian University", "avg_tuition_usd_per_year": 12000, "min_cgpa": 7.5, "url": "https://lmu.de"},
            ]}
        ],
        "agents_executed": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is True
