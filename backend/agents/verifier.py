"""
Reflection & Verification Node.

Audits candidate agent outputs against hard constraints:
1. CGPA eligibility
2. Budget compliance
3. Entity-linked factual claim verification
4. Factual grounding in raw tool observations
"""

import re
from typing import Any, Dict, List, Set

from agents.state import AgentState
from app.schemas.claim import Claim, verify_entity_claim, are_entities_matching, SUPPORTED_VERIFICATION_FIELDS


KNOWN_COUNTRIES = [
    "germany", "usa", "uk", "canada", "australia",
    "ireland", "japan", "singapore", "new zealand",
]


def _extract_observed_names_and_urls(
    observations: List[Dict[str, Any]]
) -> tuple[Set[str], Set[str]]:
    """Extract university/scholarship names and URLs from raw tool observations."""
    observed_names: Set[str] = set()
    observed_urls: Set[str] = set()

    for obs in observations:
        data = obs.get("observation", [])
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    if "name" in item:
                        observed_names.add(str(item["name"]).lower())
                    if "title" in item:
                        observed_names.add(str(item["title"]).lower())
                    if "url" in item:
                        observed_urls.add(str(item["url"]).lower())
        elif isinstance(data, dict):
            if "results" in data and isinstance(data["results"], list):
                for res in data["results"]:
                    if isinstance(res, dict):
                        if "title" in res:
                            observed_names.add(str(res["title"]).lower())
                        if "url" in res:
                            observed_urls.add(str(res["url"]).lower())

    return observed_names, observed_urls


def _get_target_country(state: AgentState) -> str | None:
    user_q = str(state.get("user_query", "")).lower()
    for country in KNOWN_COUNTRIES:
        if country in user_q:
            return country
    profile = state.get("student_profile", {})
    preferred_countries = profile.get("preferred_countries", [])
    if preferred_countries:
        return str(preferred_countries[0]).lower()
    return None


def _check_target_country_exclusivity(
    candidate_message: str,
    target_country: str,
    unis: List[Dict[str, Any]] = None,
    user_query: str = "",
) -> List[str]:
    """Flag responses that recommend universities outside the student's target country when query/profile is country-specific."""
    violations: List[str] = []
    if not target_country:
        return violations

    unis = unis or []
    target_c_lower = target_country.lower()

    for uni in unis:
        uni_name = uni.get("name", "Unknown University")
        uni_country = str(uni.get("country", "")).lower()
        if uni_country and uni_country in KNOWN_COUNTRIES and uni_country != target_c_lower:
            violations.append(
                f"Target Country Violation: Recommended university '{uni_name}' is located in {uni_country.capitalize()}, "
                f"which does not match the target country '{target_country.capitalize()}'."
            )

    return violations



def _build_entity_evidence_map(observations: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """Build a mapping of entity_name -> dictionary of observed fields."""
    evidence_map: Dict[str, Dict[str, Any]] = {}
    for obs in observations:
        data = obs.get("observation", [])
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict) and "name" in item:
                    entity_name = str(item["name"])
                    evidence_map[entity_name] = {
                        "tuition": item.get("avg_tuition_usd_per_year"),
                        "tuition_currency": item.get("tuition_currency", "USD"),
                        "tuition_period": item.get("tuition_period", "year"),
                        "min_cgpa": item.get("min_cgpa"),
                        "scholarship_amount": item.get("award_amount_usd"),
                        "rankings": item.get("qs_world_rank"),
                        "deadlines": item.get("deadline"),
                        "acceptance_rates": item.get("acceptance_rate"),
                        "admission_requirements": item.get("admission_reqs"),
                        "application_fees": item.get("application_fee"),
                    }
    return evidence_map


def _verify_entity_linked_claims(
    candidate_message: str,
    unis: List[Dict[str, Any]],
    observations: List[Dict[str, Any]],
) -> List[str]:
    """
    Performs atomic entity-linked claim verification.
    Ensures claims for 'University A' match ONLY observations for 'University A'.
    """
    violations: List[str] = []
    if not candidate_message or not unis:
        return violations

    evidence_map = _build_entity_evidence_map(observations)

    for uni in unis:
        uni_name = uni.get("name", "")
        if not uni_name or uni_name.lower() not in candidate_message.lower():
            continue

        matching_evidence = None
        for ev_entity, ev_data in evidence_map.items():
            if are_entities_matching(uni_name, ev_entity):
                matching_evidence = ev_data
                break

        if not matching_evidence:
            matching_evidence = {}

        obs_tuition = matching_evidence.get("tuition") if matching_evidence.get("tuition") is not None else uni.get("avg_tuition_usd_per_year")
        obs_cgpa = matching_evidence.get("min_cgpa") if matching_evidence.get("min_cgpa") is not None else uni.get("min_cgpa")

        effective_evidence = {
            **matching_evidence,
            "tuition": obs_tuition,
            "min_cgpa": obs_cgpa,
            "tuition_currency": matching_evidence.get("tuition_currency", "USD"),
            "tuition_period": matching_evidence.get("tuition_period", "year"),
        }

        # Check tuition claims extracted strictly from sentences/blocks referencing this uni
        sentences = [s for s in re.split(r'[\.\n]', candidate_message) if uni_name.lower() in s.lower()]
        for sentence in sentences:
            dollar_matches = re.findall(r'\$(\d{1,3}(?:,\d{3})+|\d+)', sentence)
            for d_str in dollar_matches:
                claimed_val = float(d_str.replace(",", ""))
                if 500 <= claimed_val <= 200000:
                    if not any(k in sentence.lower() for k in ["living", "total", "2-year", "loan", "roi"]):
                        claim = Claim(
                            entity=uni_name,
                            field="tuition",
                            value=claimed_val,
                            currency="USD",
                            period="year",
                        )
                        res = verify_entity_claim(claim, effective_evidence)
                        if res.status in ["contradicted", "unsupported"] and obs_tuition and abs(claimed_val - obs_tuition) > 100:
                            violations.append(
                                f"Factual Grounding Violation: Response claims tuition of ${claimed_val:,.0f} for "
                                f"'{uni_name}', but tool observation states ${obs_tuition:,.0f}."
                            )

        # Check min_cgpa claims extracted strictly from sentences/blocks referencing this uni
        cgpa_patterns = [
            r'(?:minimum|min|req|required)?\s*(?:cgpa|gpa)\s*(?:of|is|:|=)?\s*([\d]+\.?[\d]*)',
            r'(?:requires|requiring)\s*(?:a\s+minimum|a\s+min)?\s*(?:cgpa|gpa)\s*(?:of|is|:|=)?\s*([\d]+\.?[\d]*)',
        ]
        for sentence in sentences:
            for pattern in cgpa_patterns:
                cgpa_matches = re.findall(pattern, sentence, re.IGNORECASE)
                for c_str in cgpa_matches:
                    try:
                        claimed_cgpa = float(c_str)
                        if 0.0 <= claimed_cgpa <= 10.0:
                            claim = Claim(
                                entity=uni_name,
                                field="min_cgpa",
                                value=claimed_cgpa,
                            )
                            res = verify_entity_claim(claim, effective_evidence)
                            if res.status == "contradicted" and obs_cgpa and abs(claimed_cgpa - obs_cgpa) > 0.1:
                                violations.append(
                                    f"Factual Grounding Violation: Response claims minimum CGPA of {claimed_cgpa} for "
                                    f"'{uni_name}', but tool observation states {obs_cgpa}."
                                )
                    except ValueError:
                        pass

    return violations



async def verifier_node(state: AgentState) -> AgentState:
    """
    Audits accumulated agent state and final candidate message.
    """
    profile = state.get("student_profile", {})
    unis = state.get("recommended_universities", [])
    observations = state.get("observations", [])
    candidate_message = state.get("message", "")

    observed_names, observed_urls = _extract_observed_names_and_urls(observations)
    violations: List[str] = []

    student_cgpa = float(profile.get("cgpa") or 0.0)
    student_budget = float(profile.get("total_budget_usd") or 999999.0)

    # 0. DEGREE LEVEL MATCHING VERIFICATION
    profile_type = profile.get("profile_type", "undergraduate")
    if profile_type == "undergraduate" and candidate_message:
        msg_lower = candidate_message.lower()
        for pattern in [r'\bm\.?sc\.?\b', r'\bmaster\b', r'\bmasters\b', r'\bmtech\b', r'\bmba\b']:
            if re.search(pattern, msg_lower):
                violations.append(
                    "Degree Level Violation: Student profile is set to Undergraduate / Senior Secondary (Class 12th Pass), "
                    "but response recommends Master's degree programs. You MUST recommend ONLY Bachelor's degrees (B.Sc., B.Tech, BEng, BBA, BA)."
                )
                break

    # 1. CGPA VERIFICATION
    for university in unis:
        uni_name = str(university.get("name", "")).lower()
        if candidate_message and uni_name not in candidate_message.lower():
            continue
        min_cgpa = float(university.get("min_cgpa") or 0.0)
        if min_cgpa > 0 and student_cgpa > 0 and student_cgpa < min_cgpa:
            violations.append(
                f"CGPA Violation: Recommended university '{university.get('name')}' requires minimum CGPA {min_cgpa}, but student CGPA is only {student_cgpa}."
            )

    # 2. BUDGET VERIFICATION
    for university in unis:
        uni_name = str(university.get("name", "")).lower()
        if candidate_message and uni_name not in candidate_message.lower():
            continue
        tuition = float(university.get("avg_tuition_usd_per_year") or 0.0)
        if tuition > student_budget:
            violations.append(
                f"Budget Violation: University '{university.get('name')}' tuition (${tuition:,.0f}/yr) exceeds student budget (${student_budget:,.0f}/yr)."
            )

    # 2.5 TARGET COUNTRY EXCLUSIVITY VERIFICATION
    target_country = _get_target_country(state)
    if target_country:
        country_violations = _check_target_country_exclusivity(
            candidate_message, target_country, unis=unis, user_query=state.get("user_query", "")
        )
        violations.extend(country_violations)


    # 3. ENTITY-LINKED CLAIM VERIFICATION
    entity_claim_violations = _verify_entity_linked_claims(candidate_message, unis, observations)
    violations.extend(entity_claim_violations)

    # 4. MESSAGE CLAIM INSPECTION & CITATION REQUIREMENT
    if candidate_message:
        dollar_amounts = re.findall(r'\$(\d{1,3}(?:,\d{3})+|\d+)', candidate_message)
        for amt_str in dollar_amounts:
            val = float(amt_str.replace(",", ""))
            if val > student_budget and val < 200000 and "budget" not in candidate_message.lower():
                if not any(k in candidate_message.lower() for k in ["total loan", "roi", "payback", "2-year", "two year"]):
                    violations.append(f"Message Claim Violation: Text mentions expense of ${val:,.0f} which exceeds student budget of ${student_budget:,.0f}.")

        tavily_ran = any(obs.get("tool") in ["tavily_search", "search_universities", "search_scholarships"] for obs in observations)
        if tavily_ran and observed_urls:
            has_citations = any(url in candidate_message.lower() for url in observed_urls) or any(
                citation in candidate_message for citation in ["http://", "https://", "[Source:", "[Apply", "[Website"]
            )
            if not has_citations and len(candidate_message) > 50:
                violations.append("Citation Requirement: Web search facts are included in the message, but inline claim-level citations ([Source: Domain](URL)) matching observed URLs are missing.")

    # 5. GROUNDING VERIFICATION
    if unis and observed_names:
        for university in unis:
            university_name = str(university.get("name", "")).lower()
            if university_name and not any(observed_name in university_name or university_name in observed_name for observed_name in observed_names):
                violations.append(f"Grounding Warning: '{university.get('name')}' was not returned by database or search observations.")

    executed = list(state.get("agents_executed", []))
    executed.append("verifier")

    if violations:
        critique = "Verifier Reflection & Constraint Violations:\n" + "\n".join(f"• {violation}" for violation in violations)
        return {
            **state,
            "verifier_passed": False,
            "verifier_critique": critique,
            "agents_executed": executed,
        }

    return {
        **state,
        "verifier_passed": True,
        "verifier_critique": "All constraints and textual claims verified successfully.",
        "agents_executed": executed,
    }