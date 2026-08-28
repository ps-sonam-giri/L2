"""
Integration and unit tests for MCP Servers (Core Tools & Gmail MCP) using official MCP Python SDK.
"""

import json
import pytest
from httpx import AsyncClient, ASGITransport
from mcp_servers.core_tools_mcp_server import (
    app as core_app,
    handle_list_tools as core_list_tools,
    handle_call_tool as core_call_tool,
)
from mcp_servers.gmail_mcp_server import (
    app as gmail_app,
    handle_list_tools as gmail_list_tools,
    handle_call_tool as gmail_call_tool,
)


@pytest.mark.asyncio
async def test_core_tools_mcp_server_health():
    transport = ASGITransport(app=core_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("server") == "EduPilot Core Tools MCP Server"
        assert "SDK / SSE" in data.get("protocol", "")


@pytest.mark.asyncio
async def test_core_tools_mcp_server_tools_list():
    tools = await core_list_tools()
    tool_names = [t.name for t in tools]
    assert "search_universities" in tool_names
    assert "calculate_financial_breakdown" in tool_names


@pytest.mark.asyncio
async def test_core_tools_mcp_server_tools_call():
    res_list = await core_call_tool(
        "calculate_financial_breakdown",
        {
            "tuition_usd_per_year": 20000,
            "living_cost_usd_per_month": 1000,
            "duration_years": 2.0,
        },
    )
    assert len(res_list) > 0
    raw_res = json.loads(res_list[0].text)
    obs = raw_res.get("observation", {})
    assert obs.get("tuition_per_year_usd") == 20000
    assert "total_degree_cost_inr" in obs


@pytest.mark.asyncio
async def test_gmail_mcp_server_health():
    transport = ASGITransport(app=gmail_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("status") == "active"
        assert data.get("server") == "EduPilot Gmail MCP Server"


@pytest.mark.asyncio
async def test_gmail_mcp_server_tools_list_and_call():
    tools = await gmail_list_tools()
    tool_names = [t.name for t in tools]
    assert "send_email" in tool_names
    assert "draft_email" in tool_names

    res_list = await gmail_call_tool(
        "draft_email",
        {
            "to_university": "TUM",
            "program_name": "Informatics",
            "user_name": "Student Test",
        },
    )
    assert len(res_list) > 0
    raw_res = json.loads(res_list[0].text)
    assert raw_res.get("status") == "success"
    assert "draft" in raw_res

