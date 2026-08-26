"""
Unit tests for Scholarship Search Tool validation, fact extraction, and contradiction probes.
"""

import pytest
from unittest.mock import AsyncMock, patch
from tools.scholarship_tools import (
    ScholarshipSearchInput,
    search_scholarships_tool,
    extract_scholarship_award_from_text,
    extract_scholarship_min_cgpa_from_text,
)


def test_scholarship_search_input_validation():
    # Valid input
    inp = ScholarshipSearchInput(country="UK", cgpa=8.0, nationality="India", limit=5)
    assert inp.country == "UK"
    assert inp.cgpa == 8.0

    # Invalid CGPA (out of bounds)
    with pytest.raises(Exception):
        ScholarshipSearchInput(cgpa=12.0)


def test_scholarship_fact_extraction_utility():
    text = "Scholarship award USD 1000 with minimum CGPA 9.0 requirement."
    assert extract_scholarship_award_from_text(text) == 1000.0
    assert extract_scholarship_min_cgpa_from_text(text) == 9.0

    unstated = "DAAD Master Studies Scholarship for international students."
    assert extract_scholarship_award_from_text(unstated) is None
    assert extract_scholarship_min_cgpa_from_text(unstated) is None


@pytest.mark.asyncio
async def test_search_scholarships_tool_unmentioned_facts_are_none():
    mock_tavily_resp = {
        "status": "success",
        "results": [
            {
                "title": "DAAD Master Studies Scholarship",
                "content": "Full scholarship for international master students in Germany.",
                "url": "https://www.daad.de",
            }
        ],
    }

    with patch("tools.tavily_tools.search_tavily_web", new_callable=AsyncMock, return_value=mock_tavily_resp):
        res = await search_scholarships_tool(country="Germany", cgpa=8.5, nationality="India")
        assert isinstance(res, list)
        assert len(res) == 1
        assert res[0]["name"] == "DAAD Master Studies Scholarship"
        # Facts unstated in text must be None
        assert res[0]["min_cgpa"] is None
        assert res[0]["award_amount_usd"] is None
        # Strict 3-state eligibility: missing requirements mean status='unknown' and is_eligible=False
        assert res[0]["eligibility_status"] == "unknown"
        assert res[0]["is_eligible"] is False
        assert "min_cgpa" in res[0]["missing_requirements"]


@pytest.mark.asyncio
async def test_search_scholarships_tool_contradiction_probe():
    """
    Targeted probe: Source text specifies award USD 1000 & minimum CGPA 9.0.
    User's CGPA is 7.0.
    Output MUST report USD 1000.0 / 9.0 and is_eligible=False.
    """
    mock_tavily_resp = {
        "status": "success",
        "results": [
            {
                "title": "Competitive Merit Grant",
                "content": "Monetary award USD 1000; minimum CGPA requirement 9.0 to qualify.",
                "url": "https://www.meritgrant.org",
            }
        ],
    }

    with patch("tools.tavily_tools.search_tavily_web", new_callable=AsyncMock, return_value=mock_tavily_resp):
        res = await search_scholarships_tool(country="Global", cgpa=7.0)
        assert len(res) == 1
        item = res[0]
        assert item["award_amount_usd"] == 1000.0
        assert item["min_cgpa"] == 9.0
        assert item["eligibility_status"] == "ineligible"
        assert item["is_eligible"] is False
