"""
Regression tests for Phase 1: Explicit 3-State & Match Eligibility Semantics.
"""

import pytest
from app.schemas.eligibility import compute_strict_eligibility, EligibilityStatus
from tools.university_tools import compute_university_eligibility
from tools.scholarship_tools import compute_scholarship_eligibility


def test_missing_student_cgpa_returns_unknown():
    res = compute_university_eligibility(
        user_max_tuition=20000.0,
        user_min_cgpa=None,  # Missing student CGPA
        est_tuition=15000.0,
        est_min_cgpa=8.5,    # University requirement present
    )
    assert res["eligibility_status"] == "unknown"
    assert res["eligible"] is False
    assert "min_cgpa" in res["missing_requirements"]


def test_missing_university_requirement_returns_unknown():
    res = compute_university_eligibility(
        user_max_tuition=20000.0,
        user_min_cgpa=8.8,
        est_tuition=15000.0,
        est_min_cgpa=None,   # Missing university requirement
    )
    assert res["eligibility_status"] == "unknown"
    assert res["eligible"] is False
    assert "min_cgpa" in res["missing_requirements"]


def test_missing_both_cgpa_returns_unknown():
    res = compute_university_eligibility(
        user_max_tuition=20000.0,
        user_min_cgpa=None,
        est_tuition=15000.0,
        est_min_cgpa=None,
    )
    assert res["eligibility_status"] == "unknown"
    assert res["eligible"] is False


def test_valid_cgpa_comparison_eligible():
    res = compute_university_eligibility(
        user_max_tuition=30000.0,
        user_min_cgpa=8.8,
        est_tuition=15000.0,
        est_min_cgpa=8.5,
    )
    assert res["eligibility_status"] == "eligible"
    assert res["eligible"] is True


def test_valid_cgpa_comparison_ineligible():
    res = compute_university_eligibility(
        user_max_tuition=30000.0,
        user_min_cgpa=8.2,
        est_tuition=15000.0,
        est_min_cgpa=8.5,
    )
    assert res["eligibility_status"] == "ineligible"
    assert res["eligible"] is False


def test_missing_student_budget_returns_unknown():
    res = compute_university_eligibility(
        user_max_tuition=None,  # Missing budget
        user_min_cgpa=8.8,
        est_tuition=15000.0,
        est_min_cgpa=8.5,
    )
    assert res["eligibility_status"] == "unknown"
    assert res["eligible"] is False


def test_missing_tuition_returns_unknown():
    res = compute_university_eligibility(
        user_max_tuition=20000.0,
        user_min_cgpa=8.8,
        est_tuition=None,     # Missing tuition fact
        est_min_cgpa=8.5,
    )
    assert res["eligibility_status"] == "unknown"
    assert res["eligible"] is False


def test_generic_discovery_without_constraints_returns_not_evaluated():
    res = compute_university_eligibility(
        user_max_tuition=None,
        user_min_cgpa=None,
        est_tuition=15000.0,
        est_min_cgpa=8.5,
    )
    assert res["eligibility_status"] == "not_evaluated"
    assert res["match_status"] == "not_evaluated"
    assert res["eligible"] is False


def test_scholarship_eligibility_missing_student_cgpa():
    res = compute_scholarship_eligibility(
        user_cgpa=None,
        req_cgpa=8.0,
    )
    assert res["eligibility_status"] == "unknown"
    assert res["is_eligible"] is False


def test_scholarship_eligibility_known_cgpa():
    res_pass = compute_scholarship_eligibility(user_cgpa=8.5, req_cgpa=8.0)
    assert res_pass["eligibility_status"] == "eligible"
    assert res_pass["is_eligible"] is True

    res_fail = compute_scholarship_eligibility(user_cgpa=7.5, req_cgpa=8.0)
    assert res_fail["eligibility_status"] == "ineligible"
    assert res_fail["is_eligible"] is False
