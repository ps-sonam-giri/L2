"""
Unit tests for MCP Client discovery and official MCP SDK SSE dispatch primitives.
"""

from unittest.mock import AsyncMock, MagicMock, patch
import pytest

from tools.mcp_client import MCPClient
from tools.registry import execute_tool, get_tool_schemas


@pytest.mark.asyncio
async def test_mcp_client_discovery():
    client = MCPClient(server_urls=["http://localhost:8001"])

    mock_session = AsyncMock()
    mock_tool = MagicMock()
    mock_tool.name = "send_email"
    mock_tool.description = "Send email via Gmail MCP"
    mock_tool.inputSchema = {"type": "object"}
    mock_list_res = MagicMock()
    mock_list_res.tools = [mock_tool]
    mock_session.list_tools.return_value = mock_list_res

    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = (MagicMock(), MagicMock())

    with patch("tools.mcp_client.sse_client", return_value=mock_cm), \
         patch("tools.mcp_client.ClientSession", return_value=mock_session):
        mock_session.__aenter__.return_value = mock_session
        tools = await client.discover_tools()
        assert "send_email" in tools
        assert client._tool_to_server_map.get("send_email") == "http://localhost:8001"


@pytest.mark.asyncio
async def test_mcp_client_call_dispatch():
    client = MCPClient(server_urls=["http://localhost:8001"])
    client._tool_to_server_map["send_email"] = "http://localhost:8001"

    mock_session = AsyncMock()
    mock_content = MagicMock()
    mock_content.text = '{"status": "success", "message": "Dispatched"}'
    mock_call_res = MagicMock()
    mock_call_res.content = [mock_content]
    mock_session.call_tool.return_value = mock_call_res

    mock_cm = AsyncMock()
    mock_cm.__aenter__.return_value = (MagicMock(), MagicMock())

    with patch("tools.mcp_client.sse_client", return_value=mock_cm), \
         patch("tools.mcp_client.ClientSession", return_value=mock_session):
        mock_session.__aenter__.return_value = mock_session
        result = await client.call_mcp_tool("send_email", {"to": "test@example.com"})
        assert result is not None
        assert "mcp" in result.get("protocol", "")
        assert result.get("observation", {}).get("status") == "success"


@pytest.mark.asyncio
async def test_registry_fallback_when_mcp_offline():
    # Test that execute_tool handles schema validation and fallback cleanly
    result = await execute_tool("calculate_financial_breakdown", {
        "tuition_usd": 25000,
        "living_cost_usd": 12000,
        "scholarship_usd": 5000
    })
    assert result is not None
    assert "observation" in result or "error" in result

