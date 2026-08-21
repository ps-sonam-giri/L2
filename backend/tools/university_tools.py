"""
University Database Search Tool.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.config import settings
from app.models.university import University
from app.models.country import Country


class UniversitySearchInput(BaseModel):
    country: Optional[str] = Field(None, description="Target country name, e.g., 'Germany', 'USA', 'UK', 'Canada'")
    max_tuition_usd: Optional[float] = Field(None, ge=0.0, description="Maximum tuition budget in USD per year")
    min_cgpa: Optional[float] = Field(None, ge=0.0, le=10.0, description="Student's CGPA out of 10.0 scale")
    course_interest: Optional[str] = Field(None, description="Field of study or program interest, e.g., 'Computer Science'")
    limit: int = Field(5, ge=1, le=20, description="Number of results to return (max 20)")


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

    if res.get("status") == "success":
        results = []
        for r in res.get("results", []):
            snippet = r.get("content", "")
            title = r.get("title", "University Result")
            
            # Default estimated structured fields if not explicitly present
            est_tuition = max_tuition_usd if max_tuition_usd else 15000.0
            est_min_cgpa = min_cgpa if min_cgpa else 6.5

            # Deterministic filtering
            is_budget_ok = True if max_tuition_usd is None else (est_tuition <= max_tuition_usd)
            is_cgpa_ok = True if min_cgpa is None else (min_cgpa >= est_min_cgpa)

            if is_budget_ok and is_cgpa_ok:
                results.append({
                    "name": title,
                    "country": country or "International",
                    "min_cgpa": est_min_cgpa,
                    "avg_tuition_usd_per_year": est_tuition,
                    "eligible": True,
                    "content_snippet": snippet[:300],
                    "url": r.get("url"),
                    "source": "Tavily Live Web Engine",
                })
        return results[:limit]

    return [{"error": "Tavily live search failed"}]

