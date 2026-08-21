"""
Unit tests for University Search Tool validation and search execution.
"""

import pytest
from unittest.mock import AsyncMock, patch
from tools.university_tools import UniversitySearchInput, search_universities_tool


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


@pytest.mark.asyncio
async def test_search_universities_tool_execution():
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
        res = await search_universities_tool(country="Germany", course_interest="Computer Science", max_tuition_usd=15000)
        assert isinstance(res, list)
        assert len(res) == 1
        assert res[0]["name"] == "Technical University of Munich"
        assert res[0]["url"] == "https://www.tum.de"
        assert "min_cgpa" in res[0]
        assert "avg_tuition_usd_per_year" in res[0]
        assert res[0]["eligible"] is True
