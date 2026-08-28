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

    # 4.0 GPA scale conversion test (3.5/4.0 -> 8.75/10.0)
    gpa_4_scale_text = "Admission requires minimum 3.5/4.0 GPA."
    assert extract_min_cgpa_from_text(gpa_4_scale_text) == 8.75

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
        # Facts unstated in text must be None
        assert res[0]["min_cgpa"] is None
        assert res[0]["avg_tuition_usd_per_year"] is None
        # Strict 3-state eligibility: missing facts mean status='unknown' and eligible=False
        assert res[0]["eligibility_status"] == "unknown"
        assert res[0]["eligible"] is False
        assert "avg_tuition_usd_per_year" in res[0]["missing_requirements"]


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
        assert item["eligibility_status"] == "ineligible"
        assert item["eligible"] is False


@pytest.mark.asyncio
async def test_non_usd_tuition_sets_avg_tuition_usd_none():
    """
    Feed '15000 EUR per semester' input, assert resulting university dict has
    avg_tuition_usd_per_year=None and financial_fact.currency='EUR', financial_fact.period='semester'.
    """
    from app.schemas.financial import extract_financial_fact_from_text

    input_text = "Tuition is 15000 EUR per semester for international students."
    fin_fact = extract_financial_fact_from_text(input_text)
    assert fin_fact is not None
    assert fin_fact.currency == "EUR"
    assert fin_fact.period == "semester"
    assert fin_fact.amount == 15000.0

    mock_tavily_resp = {
        "status": "success",
        "results": [
            {
                "title": "Euro Tech University",
                "content": "Tuition is 15000 EUR per semester for international students.",
                "url": "https://www.eurotech.edu",
            }
        ],
    }

    with patch("tools.tavily_tools.search_tavily_web", new_callable=AsyncMock, return_value=mock_tavily_resp):
        res = await search_universities_tool(country="Germany", max_tuition_usd=20000)
        assert len(res) == 1
        item = res[0]
        assert item["avg_tuition_usd_per_year"] is None
        assert item["financial_fact"] is not None
        assert item["financial_fact"]["currency"] == "EUR"
        assert item["financial_fact"]["period"] == "semester"
        assert item["financial_fact"]["amount"] == 15000.0

