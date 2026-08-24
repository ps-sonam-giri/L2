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
    """Extract required minimum CGPA/GPA for scholarship from source text if present."""
    if not text:
        return None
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


async def _search_local_db_scholarships(
    country: Optional[str] = None,
    cgpa: Optional[float] = None,
    nationality: str = "India",
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """Query local PostgreSQL database for verified matching scholarships."""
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
                is_eligible = (cgpa is None or s.min_cgpa is None or cgpa >= s.min_cgpa)

                results.append({
                    "name": s.name,
                    "country": country or "Global",
                    "min_cgpa": s.min_cgpa,
                    "award_amount_usd": s.amount_usd,
                    "is_eligible": is_eligible,
                    "content_snippet": f"Provider: {s.provider}. Amount: ${s.amount_usd or 'N/A'}. Details: {s.description or s.name}",
                    "url": s.application_url or f"https://www.google.com/search?q={s.name.replace(' ', '+')}",
                    "source": "EduPilot Verified Database",
                })
            return results
    except Exception:
        return []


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

            is_eligible = True if (cgpa is None or req_cgpa is None) else (cgpa >= req_cgpa)

            results.append({
                "name": title,
                "country": country or "Global",
                "min_cgpa": req_cgpa,
                "award_amount_usd": award_usd,
                "is_eligible": is_eligible,
                "content_snippet": snippet[:300],
                "url": r.get("url"),
                "source": "Tavily Live Web Engine",
            })
        if results:
            return results[:limit]

    # Fallback to local PostgreSQL database search if Tavily search fails or returns empty results
    local_results = await _search_local_db_scholarships(
        country=country,
        cgpa=cgpa,
        nationality=nationality,
        limit=limit,
    )
    return local_results

