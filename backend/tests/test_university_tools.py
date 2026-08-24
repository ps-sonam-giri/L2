"""
Unit tests for University Search Tool validation, fact extraction, and contradiction probes.
"""

import pytest
from unittest.mock import AsyncMock, patch
from tools.university_tools import (
    UniversitySearchInput,
    search_universities_tool,
    extract_tuition_from_text,
    extract_min_cgpa_from_text,
)


def test_university_search_input_validation():
    # Valid input
    inp = UniversitySearchInput(country="Germany", max_tuition_usd=20000, min_cgpa=8.5, limit=5)
    assert inp.country == "Germany"
    assert inp.max_tuition_usd == 20000.0

    # Invalid CGPA (out of bounds)
    with pytest.raises(Exception):
        UniversitySearchInput(min_cgpa=15.0)

    # Invalid negative tuition
    with pytest.raises(Exception):
        UniversitySearchInput(max_tuition_usd=-500.0)


def test_university_fact_extraction_utility():
    text = "tuition USD 50000; minimum CGPA 9.0 requirement"
    assert extract_tuition_from_text(text) == 50000.0
    assert extract_min_cgpa_from_text(text) == 9.0

    unspecified = "TUM is a top public research university in Munich, Germany."
    assert extract_tuition_from_text(unspecified) is None
    assert extract_min_cgpa_from_text(unspecified) is None


@pytest.mark.asyncio
async def test_search_universities_tool_unmentioned_facts_are_none():
    mock_tavily_resp = {
        "status": "success",
        "results": [
            {
                "title": "Technical University of Munich",
                "content": "TUM is a top public research university in Munich, Germany.",
                "url": "https://www.tum.de",
            }
        ],
    }

    with patch("tools.tavily_tools.search_tavily_web", new_callable=AsyncMock, return_value=mock_tavily_resp):
        res = await search_universities_tool(country="Germany", course_interest="Computer Science", max_tuition_usd=15000, min_cgpa=8.0)
        assert isinstance(res, list)
        assert len(res) == 1
        assert res[0]["name"] == "Technical University of Munich"
        assert res[0]["url"] == "https://www.tum.de"
        # Facts unstated in text must be None, NOT copied from user limits
        assert res[0]["min_cgpa"] is None
        assert res[0]["avg_tuition_usd_per_year"] is None
        assert res[0]["eligible"] is True


@pytest.mark.asyncio
async def test_search_universities_tool_contradiction_probe():
    """
    Targeted probe: Source text specifies USD 50,000 tuition & CGPA 9.0 requirement.
    User filter passes USD 20,000 budget & CGPA 7.0.
    Output MUST report extracted 50,000 / 9.0 and eligible=False.
    """
    mock_tavily_resp = {
        "status": "success",
        "results": [
            {
                "title": "Elite Expensive University",
                "content": "Program tuition USD 50000 per year; minimum CGPA requirement 9.0 for admission.",
                "url": "https://www.expensive-uni.edu",
            }
        ],
    }

    with patch("tools.tavily_tools.search_tavily_web", new_callable=AsyncMock, return_value=mock_tavily_resp):
        res = await search_universities_tool(country="USA", max_tuition_usd=20000, min_cgpa=7.0)
        assert len(res) == 1
        item = res[0]
        assert item["avg_tuition_usd_per_year"] == 50000.0
        assert item["min_cgpa"] == 9.0
        assert item["eligible"] is False
