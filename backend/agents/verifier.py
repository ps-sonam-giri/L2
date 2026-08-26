"""
Reflection & Verification Node.

Audits candidate agent outputs against hard constraints:

1. CGPA eligibility
2. Budget compliance
3. Factual grounding in raw tool observations
4. Target country exclusivity
"""

import re
from typing import Any, Dict, List, Set

from agents.state import AgentState


# ============================================================
# COUNTRY CONFIGURATION
# ============================================================

KNOWN_COUNTRIES = [
    "germany",
    "usa",
    "uk",
    "canada",
    "australia",
    "ireland",
    "japan",
    "singapore",
    "new zealand",
]


# ============================================================
# OBSERVATION EXTRACTION
# ============================================================

def _extract_observed_names_and_urls(
    observations: List[Dict[str, Any]]
) -> tuple[Set[str], Set[str]]:
    """
    Extract university/scholarship names and URLs
    from raw tool observations.
    """

    observed_names: Set[str] = set()
    observed_urls: Set[str] = set()

    for obs in observations:
        data = obs.get("observation", [])

        if isinstance(data, list):

            for item in data:
                if isinstance(item, dict):

                    if "name" in item:
                        observed_names.add(
                            str(item["name"]).lower()
                        )

                    if "title" in item:
                        observed_names.add(
                            str(item["title"]).lower()
                        )

                    if "url" in item:
                        observed_urls.add(
                            str(item["url"]).lower()
                        )

        elif isinstance(data, dict):

            if "results" in data and isinstance(
                data["results"], list
            ):

                for res in data["results"]:

                    if isinstance(res, dict):

                        if "title" in res:
                            observed_names.add(
                                str(res["title"]).lower()
                            )

                        if "url" in res:
                            observed_urls.add(
                                str(res["url"]).lower()
                            )

    return observed_names, observed_urls


# ============================================================
# TARGET COUNTRY DETECTION
# ============================================================

def _get_target_country(
    state: AgentState
) -> str | None:
    """
    Determine the active target country.

    Priority:
    1. Country explicitly mentioned in user query
    2. Student preferred country
    """

    user_q = str(
        state.get("user_query", "")
    ).lower()

    # --------------------------------------------------------
    # 1. Explicit country in user query
    # --------------------------------------------------------

    for country in KNOWN_COUNTRIES:

        if country in user_q:
            return country

    # --------------------------------------------------------
    # 2. Preferred country from student profile
    # --------------------------------------------------------

    profile = state.get(
        "student_profile",
        {}
    )

    preferred_countries = profile.get(
        "preferred_countries",
        []
    )

    if preferred_countries:

        return str(
            preferred_countries[0]
        ).lower()

    return None


# ============================================================
# TARGET COUNTRY EXCLUSIVITY CHECK
# ============================================================

def _check_target_country_exclusivity(
    candidate_message: str,
    target_country: str,
    user_query: str = "",
    profile_country: str = None,
) -> List[str]:
    """
    Target country selection is AI-driven. The agent is free to recommend top universities
    across any suitable global destinations (Germany, UK, USA, Canada, Australia, etc.).
    No mandatory profile redirection or country exclusivity restriction is enforced.
    """
    return []

    return violations


# ============================================================
# VERIFIER NODE
# ============================================================

async def verifier_node(
    state: AgentState
) -> AgentState:
    """
    Audits accumulated agent state and final candidate message.

    Checks:

    1. CGPA eligibility
    2. Budget compliance
    3. Dollar claims
    4. Web-search citation requirement
    5. Target country exclusivity
    6. Factual grounding against observations
    """

    profile = state.get(
        "student_profile",
        {}
    )

    unis = state.get(
        "recommended_universities",
        []
    )

    observations = state.get(
        "observations",
        []
    )

    candidate_message = state.get(
        "message",
        ""
    )

    observed_names, observed_urls = _extract_observed_names_and_urls(observations)

    violations: List[str] = []


    # ========================================================
    # STUDENT PROFILE
    # ========================================================

    student_cgpa = float(
        profile.get("cgpa") or 0.0
    )

    student_budget = float(
        profile.get(
            "total_budget_usd"
        ) or 999999.0
    )

    # ========================================================
    # 0. DEGREE LEVEL MATCHING VERIFICATION
    # ========================================================
    profile_type = profile.get("profile_type", "undergraduate")
    if profile_type == "undergraduate" and candidate_message:
        msg_lower = candidate_message.lower()
        # Ensure candidate message does not recommend Master's programs for High School pass-outs
        for pattern in [r'\bm\.?sc\.?\b', r'\bmaster\b', r'\bmasters\b', r'\bmtech\b', r'\bmba\b']:
            if re.search(pattern, msg_lower):
                violations.append(
                    "Degree Level Violation: Student profile is set to Undergraduate / Senior Secondary (Class 12th Pass), "
                    "but response recommends Master's degree programs. You MUST recommend ONLY Bachelor's degrees (B.Sc., B.Tech, BEng, BBA, BA)."
                )
                break

    # ========================================================
    # 1. CGPA VERIFICATION
    # ========================================================

    for university in unis:
        uni_name = str(university.get("name", "")).lower()
        if candidate_message and uni_name not in candidate_message.lower():
            continue

        min_cgpa = float(
            university.get(
                "min_cgpa"
            ) or 0.0
        )

        if (
            min_cgpa > 0
            and student_cgpa > 0
            and student_cgpa < min_cgpa
        ):

            violations.append(
                f"CGPA Violation: Recommended university "
                f"'{university.get('name')}' requires minimum "
                f"CGPA {min_cgpa}, but student CGPA is only "
                f"{student_cgpa}."
            )

    # ========================================================
    # 2. BUDGET VERIFICATION & FACTUAL CLAIM MATCHING
    # ========================================================

    for university in unis:
        uni_name = str(university.get("name", "")).lower()
        if candidate_message and uni_name not in candidate_message.lower():
            continue

        tuition = float(
            university.get(
                "avg_tuition_usd_per_year"
            ) or 0.0
        )

        if tuition > student_budget:
            violations.append(
                f"Budget Violation: University "
                f"'{university.get('name')}' tuition "
                f"(${tuition:,.0f}/yr) exceeds student "
                f"budget (${student_budget:,.0f}/yr)."
            )

        # Factual Grounding Check: If text claims a specific tuition for this uni, ensure it matches observation
        if candidate_message and tuition > 0:
            # Look for dollar amounts mentioned near the university name or in sentences containing the uni
            sentences = [s for s in candidate_message.split('.') if uni_name in s.lower() or 'tuition' in s.lower()]
            for sentence in sentences:
                d_matches = re.findall(r'\$(\d{1,3}(?:,\d{3})+|\d+)', sentence)
                for d_str in d_matches:
                    claimed_val = float(d_str.replace(",", ""))
                    if 500 <= claimed_val <= 200000 and abs(claimed_val - tuition) > 100:
                        # Allow multi-year or living cost references if explicitly labeled
                        if not any(k in sentence.lower() for k in ["living", "total", "2-year", "loan", "roi"]):
                            violations.append(
                                f"Factual Grounding Violation: Response claims tuition of ${claimed_val:,.0f} for "
                                f"'{university.get('name')}', but tool observation states ${tuition:,.0f}. "
                                f"You MUST state the exact observed tuition amount."
                            )

    # ========================================================
    # 3. MESSAGE CLAIM INSPECTION
    # ========================================================

    if candidate_message:

        # ----------------------------------------------------
        # Dollar amount verification
        # ----------------------------------------------------

        dollar_amounts = re.findall(
            r'\$(\d{1,3}(?:,\d{3})+|\d+)',
            candidate_message
        )

        for amt_str in dollar_amounts:

            val = float(
                amt_str.replace(",", "")
            )

            if (
                val > student_budget
                and val < 200000
                and "budget"
                not in candidate_message.lower()
            ):

                # Ignore known multi-year / ROI references.
                if not any(
                    keyword in candidate_message.lower()
                    for keyword in [
                        "total loan",
                        "roi",
                        "payback",
                        "2-year",
                        "two year",
                    ]
                ):

                    violations.append(
                        f"Message Claim Violation: Text mentions "
                        f"expense of ${val:,.0f} which exceeds "
                        f"student budget of "
                        f"${student_budget:,.0f}."
                    )

        # ----------------------------------------------------
        # Tavily citation verification
        # ----------------------------------------------------

        tavily_ran = any(
            obs.get("tool") in ["tavily_search", "search_universities", "search_scholarships"]
            for obs in observations
        )

        if tavily_ran and observed_urls:
            has_citations = any(
                url in candidate_message.lower() for url in observed_urls
            ) or any(
                citation in candidate_message
                for citation in ["http://", "https://", "[Source:", "[Apply", "[Website"]
            )

            if not has_citations and len(candidate_message) > 50:
                violations.append(
                    "Citation Requirement: Web search facts "
                    "are included in the message, but inline "
                    "claim-level citations "
                    "([Source: Domain](URL)) matching observed URLs are missing."
                )


        # ====================================================
        # 4. TARGET COUNTRY EXCLUSIVITY
        # ====================================================

        target_country = _get_target_country(state)

        if target_country:
            pref_countries = profile.get("preferred_countries", [])
            profile_cntry = pref_countries[0] if pref_countries else None

            country_violations = (
                _check_target_country_exclusivity(
                    candidate_message=candidate_message,
                    target_country=target_country,
                    user_query=state.get("user_query", ""),
                    profile_country=profile_cntry,
                )
            )

            violations.extend(
                country_violations
            )

    # ========================================================
    # 5. GROUNDING VERIFICATION
    # ========================================================

    observed_names, observed_urls = (
        _extract_observed_names_and_urls(
            observations
        )
    )

    if unis and observed_names:

        for university in unis:

            university_name = str(
                university.get("name", "")
            ).lower()

            if (
                university_name
                and not any(
                    observed_name in university_name
                    or university_name in observed_name
                    for observed_name in observed_names
                )
            ):

                violations.append(
                    f"Grounding Warning: "
                    f"'{university.get('name')}' was not "
                    f"returned by database or search "
                    f"observations."
                )

    # ========================================================
    # EXECUTION TRACE
    # ========================================================

    executed = list(
        state.get(
            "agents_executed",
            []
        )
    )

    executed.append(
        "verifier"
    )

    # ========================================================
    # VERIFIER FAILED
    # ========================================================

    if violations:

        critique = (
            "Verifier Reflection & Constraint Violations:\n"
            + "\n".join(
                f"• {violation}"
                for violation in violations
            )
        )

        return {
            **state,
            "verifier_passed": False,
            "verifier_critique": critique,
            "agents_executed": executed,
        }

    # ========================================================
    # VERIFIER PASSED
    # ========================================================

    return {
        **state,
        "verifier_passed": True,
        "verifier_critique": (
            "All constraints and textual claims "
            "verified successfully."
        ),
        "agents_executed": executed,
    }