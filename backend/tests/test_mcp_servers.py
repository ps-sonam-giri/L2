"""
Integration and unit tests for MCP Servers (Core Tools & Gmail MCP).
"""

import pytest
from httpx import AsyncClient, ASGITransport
from mcp_servers.core_tools_mcp_server import app as core_app
from mcp_servers.gmail_mcp_server import app as gmail_app


@pytest.mark.asyncio
async def test_core_tools_mcp_server_initialize():
    transport = ASGITransport(app=core_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {},
        }
        resp = await client.post("/mcp", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("result", {}).get("serverInfo", {}).get("name") == "EduPilot Core Tools MCP Server"


@pytest.mark.asyncio
async def test_core_tools_mcp_server_tools_list():
    transport = ASGITransport(app=core_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/list",
            "params": {},
        }
        resp = await client.post("/mcp", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        tools = data.get("result", {}).get("tools", [])
        tool_names = [t["name"] for t in tools]
        assert "search_universities" in tool_names
        assert "calculate_financial_breakdown" in tool_names


@pytest.mark.asyncio
async def test_core_tools_mcp_server_tools_call():
    transport = ASGITransport(app=core_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        payload = {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "calculate_financial_breakdown",
                "arguments": {
                    "tuition_usd_per_year": 20000,
                    "living_cost_usd_per_month": 1000,
                    "duration_years": 2.0,
                },
            },
        }
        resp = await client.post("/mcp", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert "result" in data
        raw_res = data["result"].get("raw", {})
        obs = raw_res.get("observation", {})
        assert obs.get("tuition_per_year_usd") == 20000
        assert "total_degree_cost_inr" in obs



@pytest.mark.asyncio
async def test_gmail_mcp_server_initialize():
    transport = ASGITransport(app=gmail_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data.get("status") == "active"
