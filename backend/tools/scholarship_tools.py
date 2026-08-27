"""
Scholarship Matching Tool.
"""

import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ScholarshipSearchInput(BaseModel):
    country: Optional[str] = Field(None, description="Target country or 'All'")
    cgpa: Optional[float] = Field(None, ge=0.0, le=10.0, description="Student's CGPA score out of 10")
    nationality: str = Field("India", description="Student's nationality")
    limit: int = Field(5, ge=1, le=20, description="Maximum scholarships to return (max 20)")


def extract_scholarship_award_from_text(text: str) -> Optional[float]:
    """Extract scholarship award amount in USD from source text if present."""
    if not text:
        return None
    patterns = [
        r'(?:award|grant|stipend|amount|worth)[^\d]*?(?:USD|\$)\s*([\d,]+(?:\.\d+)?)',
        r'(?:USD|\$)\s*([\d,]+(?:\.\d+)?)\s*(?:award|grant|scholarship|stipend|funding)',
        r'up to\s*(?:USD|\$)\s*([\d,]+(?:\.\d+)?)',
    ]
    for pattern in patterns:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            try:
                val = float(m.group(1).replace(',', ''))
                if val >= 10:
                    return val
            except ValueError:
                pass
    return None


def extract_scholarship_min_cgpa_from_text(text: str) -> Optional[float]:
    """Extract required minimum CGPA/GPA for scholarship with 4.0 vs 10.0 scale detection."""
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


from app.schemas.eligibility import evaluate_cgpa_eligibility, EligibilityStatus


def compute_scholarship_eligibility(
    user_cgpa: Optional[float],
    req_cgpa: Optional[float],
) -> Dict[str, Any]:
    """
    Computes strict 3-state scholarship eligibility: 'eligible', 'ineligible', or 'unknown'.
    Missing requirements are NEVER treated as eligible.
    """
    if user_cgpa is None and req_cgpa is None:
        status, reason = EligibilityStatus.NOT_EVALUATED, "No student CGPA provided and requirement not specified."
        is_elig = False
        missing = []
    else:
        status, reason = evaluate_cgpa_eligibility(user_cgpa, req_cgpa)
        is_elig = (status == EligibilityStatus.ELIGIBLE)
        missing = ["min_cgpa"] if status == EligibilityStatus.UNKNOWN and req_cgpa is None else []

    return {
        "eligibility_status": status.value,
        "is_eligible": is_elig,
        "missing_requirements": missing,
        "reason": reason,
    }


async def _search_local_db_scholarships(
    country: Optional[str] = None,
    cgpa: Optional[float] = None,
    nationality: str = "India",
    limit: int = 5,
) -> Dict[str, Any]:
    """Query local PostgreSQL database for verified matching scholarships with typed error handling."""
    try:
        from app.database import AsyncSessionLocal
        from app.models.scholarship import Scholarship
        from sqlalchemy import select

        async with AsyncSessionLocal() as session:
            stmt = select(Scholarship).where(Scholarship.is_active == True)
            if cgpa is not None:
                stmt = stmt.where((Scholarship.min_cgpa == None) | (Scholarship.min_cgpa <= cgpa))

            stmt = stmt.limit(limit)
            res = await session.execute(stmt)
            schol = res.scalars().all()

            results = []
            for s in schol:
                elig = compute_scholarship_eligibility(user_cgpa=cgpa, req_cgpa=s.min_cgpa)

                results.append({
                    "name": s.name,
                    "country": country or "Global",
                    "min_cgpa": s.min_cgpa,
                    "award_amount_usd": s.amount_usd,
                    "eligibility_status": elig["eligibility_status"],
                    "is_eligible": elig["is_eligible"],
                    "missing_requirements": elig["missing_requirements"],
                    "eligibility_reason": elig["reason"],
                    "content_snippet": f"Provider: {s.provider}. Amount: ${s.amount_usd or 'N/A'}. Details: {s.description or s.name}",
                    "url": s.application_url or f"https://www.google.com/search?q={s.name.replace(' ', '+')}",
                    "source": "EduPilot Verified Database",
                })
            return {"status": "success", "data": results}
    except Exception as e:
        return {
            "status": "error",
            "error_type": "DATABASE_ERROR",
            "message": f"Database unavailable: {str(e)}",
            "data": [],
        }


async def search_scholarships_tool(
    country: Optional[str] = None,
    cgpa: Optional[float] = None,
    nationality: str = "India",
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """
    Search scholarships matching student eligibility and country with structured attributes and CGPA filtering.
    """
    from tools.tavily_tools import search_tavily_web

    target_country = country if (country and country.strip()) else "international destinations"
    query = f"scholarships for {nationality} students in {target_country} 2025 2026 eligibility application deadline"
    if cgpa:
        query += f" CGPA {cgpa}"

    res = await search_tavily_web(query=query, max_results=min(limit, 10))

    if res.get("status") == "success" and res.get("results"):
        results = []
        for r in res.get("results", []):
            title = r.get("title", "Scholarship Result")
            snippet = r.get("content", "")
            full_text = f"{title} {snippet}"

            # Extract structured fields ONLY from authoritative source text
            award_usd = extract_scholarship_award_from_text(full_text)
            req_cgpa = extract_scholarship_min_cgpa_from_text(full_text)

            elig = compute_scholarship_eligibility(user_cgpa=cgpa, req_cgpa=req_cgpa)

            results.append({
                "name": title,
                "country": country or "Global",
                "min_cgpa": req_cgpa,
                "award_amount_usd": award_usd,
                "eligibility_status": elig["eligibility_status"],
                "is_eligible": elig["is_eligible"],
                "missing_requirements": elig["missing_requirements"],
                "eligibility_reason": elig["reason"],
                "content_snippet": snippet[:300],
                "url": r.get("url"),
                "source": "Tavily Live Web Engine",
            })
        if results:
            return results[:limit]

    # Fallback to local PostgreSQL database search if Tavily search fails or returns empty results
    local_db_res = await _search_local_db_scholarships(
        country=country,
        cgpa=cgpa,
        nationality=nationality,
        limit=limit,
    )
    if isinstance(local_db_res, dict) and local_db_res.get("status") == "error":
        return [{"status": "error", "error_type": "DATABASE_ERROR", "message": local_db_res.get("message")}]
    return local_db_res.get("data", []) if isinstance(local_db_res, dict) else local_db_res


