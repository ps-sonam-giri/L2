"""
University Database Search Tool.
"""

import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class UniversitySearchInput(BaseModel):
    country: Optional[str] = Field(None, description="Target country name, e.g., 'Germany', 'USA', 'UK', 'Canada'")
    max_tuition_usd: Optional[float] = Field(None, ge=0.0, description="Maximum tuition budget in USD per year")
    min_cgpa: Optional[float] = Field(None, ge=0.0, le=10.0, description="Student's CGPA out of 10.0 scale")
    course_interest: Optional[str] = Field(None, description="Field of study or program interest, e.g., 'Computer Science'")
    limit: int = Field(5, ge=1, le=20, description="Number of results to return (max 20)")


def extract_tuition_from_text(text: str) -> Optional[float]:
    """Extract tuition fee from source text if present."""
    if not text:
        return None
    patterns = [
        r'(?:tuition|fees?)[^\d]*?(?:USD|\$)\s*([\d,]+(?:\.\d+)?)',
        r'(?:USD|\$)\s*([\d,]+(?:\.\d+)?)\s*(?:per year|/year|tuition|annual)',
        r'(?:tuition|fees?)\s*(?:of|is|:)?\s*(?:USD|\$)?\s*([\d,]+(?:\.\d+)?)',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            try:
                val = float(m.group(1).replace(',', ''))
                if val >= 100:
                    return val
            except ValueError:
                pass
    return None


def extract_min_cgpa_from_text(text: str) -> Optional[float]:
    """Extract minimum required CGPA from source text with scale detection (4.0 vs 10.0 scale)."""
    if not text:
        return None

    # Check for explicit scale like "3.5/4.0" or "3.5 out of 4"
    scale_match = re.search(r'([\d]+\.?[\d]*)\s*(?:\/|out of)\s*(4\.0|4|10\.0|10)', text, re.IGNORECASE)
    if scale_match:
        try:
            score = float(scale_match.group(1))
            scale = float(scale_match.group(2))
            if scale == 4.0 or scale == 4:
                return round(min(10.0, (score / 4.0) * 10.0), 2)
            elif scale == 10.0 or scale == 10:
                return round(min(10.0, score), 2)
        except ValueError:
            pass

    patterns = [
        r'(?:minimum|min|req|required)?\s*cgpa[^\d]*?([\d]+\.?[\d]*)',
        r'gpa[^\d]*?([\d]+\.?[\d]*)',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            try:
                val = float(m.group(1))
                if 0.0 <= val <= 10.0:
                    return val
            except ValueError:
                pass
    return None


def compute_university_eligibility(
    user_max_tuition: Optional[float],
    user_min_cgpa: Optional[float],
    est_tuition: Optional[float],
    est_min_cgpa: Optional[float],
) -> Dict[str, Any]:
    """
    Computes strict 3-state eligibility: 'eligible', 'ineligible', or 'unknown'.
    Missing requirements are NEVER treated as eligible.
    """
    missing_requirements = []
    if user_max_tuition is not None and est_tuition is None:
        missing_requirements.append("avg_tuition_usd_per_year")
    if user_min_cgpa is not None and est_min_cgpa is None:
        missing_requirements.append("min_cgpa")

    # If user specified budget/CGPA constraints but facts are missing, status is 'unknown'
    if missing_requirements:
        return {
            "eligibility_status": "unknown",
            "eligible": False,  # Strict: missing facts are NOT eligible
            "missing_requirements": missing_requirements,
            "reason": f"Insufficient source data to verify: {', '.join(missing_requirements)}",
        }

    is_budget_ok = True if user_max_tuition is None else (est_tuition <= user_max_tuition)
    is_cgpa_ok = True if user_min_cgpa is None else (user_min_cgpa >= est_min_cgpa)

    if is_budget_ok and is_cgpa_ok:
        return {
            "eligibility_status": "eligible",
            "eligible": True,
            "missing_requirements": [],
            "reason": "All specified tuition and CGPA constraints sourced and satisfied.",
        }
    else:
        reasons = []
        if not is_budget_ok:
            reasons.append(f"Tuition (${est_tuition:,.0f}/yr) exceeds budget (${user_max_tuition:,.0f}/yr)")
        if not is_cgpa_ok:
            reasons.append(f"Required CGPA ({est_min_cgpa}) exceeds student CGPA ({user_min_cgpa})")
        return {
            "eligibility_status": "ineligible",
            "eligible": False,
            "missing_requirements": [],
            "reason": "; ".join(reasons),
        }


async def _search_local_db_universities(
    country: Optional[str] = None,
    max_tuition_usd: Optional[float] = None,
    min_cgpa: Optional[float] = None,
    course_interest: Optional[str] = None,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """Query local PostgreSQL database for verified matching universities."""
    try:
        from app.database import AsyncSessionLocal
        from app.models.university import University
        from app.models.country import Country
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload

        async with AsyncSessionLocal() as session:
            stmt = select(University).options(selectinload(University.country)).where(University.is_active == True)
            if country and country.strip() and country.lower() not in ["global", "all", "international"]:
                stmt = stmt.join(Country).where(Country.name.ilike(f"%{country.strip()}%"))
            
            if max_tuition_usd is not None:
                stmt = stmt.where(University.avg_tuition_usd_per_year <= max_tuition_usd)

            stmt = stmt.order_by(University.qs_world_rank.asc().nulls_last()).limit(limit)
            res = await session.execute(stmt)
            unis = res.scalars().all()

            results = []
            for u in unis:
                c_name = u.country.name if u.country else (country or "International")
                elig = compute_university_eligibility(
                    user_max_tuition=max_tuition_usd,
                    user_min_cgpa=min_cgpa,
                    est_tuition=u.avg_tuition_usd_per_year,
                    est_min_cgpa=u.min_cgpa,
                )

                results.append({
                    "name": u.name,
                    "country": c_name,
                    "min_cgpa": u.min_cgpa,
                    "avg_tuition_usd_per_year": u.avg_tuition_usd_per_year,
                    "eligibility_status": elig["eligibility_status"],
                    "eligible": elig["eligible"],
                    "missing_requirements": elig["missing_requirements"],
                    "eligibility_reason": elig["reason"],
                    "content_snippet": f"QS World Rank: #{u.qs_world_rank or 'N/A'}. City: {u.location_city or ''}. Overview: {u.overview or u.name}",
                    "url": u.website or f"https://www.google.com/search?q={u.name.replace(' ', '+')}",
                    "source": "EduPilot Verified Database",
                })
            return results
    except Exception:
        return []


async def search_universities_tool(
    country: Optional[str] = None,
    max_tuition_usd: Optional[float] = None,
    min_cgpa: Optional[float] = None,
    course_interest: Optional[str] = None,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """
    Search universities matching country, budget, and academic criteria with structured attributes and deterministic filtering.
    """
    from tools.tavily_tools import search_tavily_web

    target_country = country if (country and country.strip()) else "global top destinations"
    query = f"top universities for {course_interest or 'Computer Science'} in {target_country} QS rank tuition fees 2025 2026"
    if max_tuition_usd:
        query += f" tuition under {max_tuition_usd} USD"
    if min_cgpa:
        query += f" minimum CGPA requirement {min_cgpa}"

    res = await search_tavily_web(query=query, max_results=min(limit, 10))

    if res.get("status") == "success" and res.get("results"):
        results = []
        for r in res.get("results", []):
            snippet = r.get("content", "")
            title = r.get("title", "University Result")
            full_text = f"{title} {snippet}"
            
            # Extract structured fields ONLY from authoritative source text
            est_tuition = extract_tuition_from_text(full_text)
            est_min_cgpa = extract_min_cgpa_from_text(full_text)

            # Strict 3-state eligibility computation
            elig = compute_university_eligibility(
                user_max_tuition=max_tuition_usd,
                user_min_cgpa=min_cgpa,
                est_tuition=est_tuition,
                est_min_cgpa=est_min_cgpa,
            )

            results.append({
                "name": title,
                "country": country or "International",
                "min_cgpa": est_min_cgpa,
                "avg_tuition_usd_per_year": est_tuition,
                "eligibility_status": elig["eligibility_status"],
                "eligible": elig["eligible"],
                "missing_requirements": elig["missing_requirements"],
                "eligibility_reason": elig["reason"],
                "content_snippet": snippet[:300],
                "url": r.get("url"),
                "source": "Tavily Live Web Engine",
            })
        if results:
            return results[:limit]

    # Fallback to local PostgreSQL database search if Tavily search fails or returns empty results
    local_results = await _search_local_db_universities(
        country=country,
        max_tuition_usd=max_tuition_usd,
        min_cgpa=min_cgpa,
        course_interest=course_interest,
        limit=limit,
    )
    return local_results

