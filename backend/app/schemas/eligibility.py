"""
EduPilot AI – Explicit 3-State & Match Eligibility Schema & Evaluation Logic.
Supports ELIGIBLE, INELIGIBLE, UNKNOWN, and NOT_EVALUATED statuses.
"""

from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EligibilityStatus(str, Enum):
    ELIGIBLE = "eligible"
    INELIGIBLE = "ineligible"
    UNKNOWN = "unknown"
    NOT_EVALUATED = "not_evaluated"


class EligibilityEvaluationResult(BaseModel):
    eligibility_status: EligibilityStatus = Field(..., description="Structured 3-state or not_evaluated status")
    match_status: str = Field(..., description="String alias of status for backwards compatibility")
    eligible: bool = Field(False, description="True ONLY when status is ELIGIBLE")
    is_eligible: bool = Field(False, description="Alias of eligible")
    missing_requirements: List[str] = Field(default_factory=list)
    reason: str = Field(..., description="Explanation of eligibility evaluation decision")


def evaluate_cgpa_eligibility(
    user_cgpa: Optional[float],
    req_cgpa: Optional[float],
) -> tuple[EligibilityStatus, str]:
    """
    Evaluates CGPA eligibility:
    - Student CGPA missing -> UNKNOWN
    - Requirement missing -> UNKNOWN
    - Both available: user >= req -> ELIGIBLE, else INELIGIBLE
    """
    if user_cgpa is None and req_cgpa is None:
        return EligibilityStatus.UNKNOWN, "Neither student CGPA nor requirement available."
    if user_cgpa is None:
        return EligibilityStatus.UNKNOWN, f"Student CGPA is missing (required CGPA: {req_cgpa})."
    if req_cgpa is None:
        return EligibilityStatus.UNKNOWN, "Minimum CGPA requirement is not specified in source context."
    
    if user_cgpa >= req_cgpa:
        return EligibilityStatus.ELIGIBLE, f"Student CGPA ({user_cgpa}) satisfies minimum required CGPA ({req_cgpa})."
    else:
        return EligibilityStatus.INELIGIBLE, f"Required CGPA ({req_cgpa}) exceeds student CGPA ({user_cgpa})."


def evaluate_budget_eligibility(
    user_budget: Optional[float],
    est_tuition: Optional[float],
) -> tuple[EligibilityStatus, str]:
    """
    Evaluates budget eligibility:
    - Student budget missing -> UNKNOWN
    - Tuition missing -> UNKNOWN
    - Both available: tuition <= budget -> ELIGIBLE, else INELIGIBLE
    """
    if user_budget is None and est_tuition is None:
        return EligibilityStatus.UNKNOWN, "Neither student budget nor tuition fee available."
    if user_budget is None:
        return EligibilityStatus.UNKNOWN, f"Student budget is missing (estimated tuition: ${est_tuition:,.0f}/yr)." if est_tuition else "Student budget is missing."
    if est_tuition is None:
        return EligibilityStatus.UNKNOWN, "Tuition fee is not specified in source context."

    if est_tuition <= user_budget:
        return EligibilityStatus.ELIGIBLE, f"Estimated tuition (${est_tuition:,.0f}/yr) is within student budget (${user_budget:,.0f}/yr)."
    else:
        return EligibilityStatus.INELIGIBLE, f"Tuition (${est_tuition:,.0f}/yr) exceeds budget (${user_budget:,.0f}/yr)."


def compute_strict_eligibility(
    user_max_tuition: Optional[float],
    user_min_cgpa: Optional[float],
    est_tuition: Optional[float],
    est_min_cgpa: Optional[float],
) -> EligibilityEvaluationResult:
    """
    Computes strict eligibility across tuition and CGPA constraints.
    If no user constraints were specified at all -> match_status="not_evaluated".
    If user provided constraints but data is missing -> UNKNOWN.
    If conflict -> INELIGIBLE.
    If all specified criteria satisfied -> ELIGIBLE.
    """
    # 1. Generic discovery check (user provided NO constraints at all)
    if user_max_tuition is None and user_min_cgpa is None:
        return EligibilityEvaluationResult(
            eligibility_status=EligibilityStatus.NOT_EVALUATED,
            match_status=EligibilityStatus.NOT_EVALUATED.value,
            eligible=False,
            is_eligible=False,
            missing_requirements=[],
            reason="No student constraints provided; generic discovery match."
        )

    evaluations: List[tuple[str, EligibilityStatus, str]] = []
    missing_reqs: List[str] = []

    # Evaluate CGPA constraint
    st_cgpa, msg_cgpa = evaluate_cgpa_eligibility(user_min_cgpa, est_min_cgpa)
    evaluations.append(("min_cgpa", st_cgpa, msg_cgpa))
    if st_cgpa == EligibilityStatus.UNKNOWN and (user_min_cgpa is not None or est_min_cgpa is not None):
        missing_reqs.append("min_cgpa")
    elif st_cgpa == EligibilityStatus.UNKNOWN:
        missing_reqs.append("min_cgpa")

    # Evaluate Budget constraint
    st_bud, msg_bud = evaluate_budget_eligibility(user_max_tuition, est_tuition)
    evaluations.append(("avg_tuition_usd_per_year", st_bud, msg_bud))
    if st_bud == EligibilityStatus.UNKNOWN:
        missing_reqs.append("avg_tuition_usd_per_year")


    # Determine final aggregated status
    statuses = [e[1] for e in evaluations]
    reasons = [e[2] for e in evaluations]

    if EligibilityStatus.INELIGIBLE in statuses:
        final_status = EligibilityStatus.INELIGIBLE
    elif EligibilityStatus.UNKNOWN in statuses:
        final_status = EligibilityStatus.UNKNOWN
    elif all(s == EligibilityStatus.ELIGIBLE for s in statuses):
        final_status = EligibilityStatus.ELIGIBLE
    else:
        final_status = EligibilityStatus.UNKNOWN

    is_elig = (final_status == EligibilityStatus.ELIGIBLE)

    return EligibilityEvaluationResult(
        eligibility_status=final_status,
        match_status=final_status.value,
        eligible=is_elig,
        is_eligible=is_elig,
        missing_requirements=missing_reqs,
        reason="; ".join(reasons)
    )
