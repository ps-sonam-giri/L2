"""
EduPilot AI – Model Context Protocol (MCP) Client Module.

Provides discovery and tool execution primitives to invoke tools registered on
external or local MCP servers using the official MCP Python SDK and SSE transport.
"""

import asyncio
import json
import time
from typing import Any, Dict, List, Optional

import structlog
from mcp.client.session import ClientSession
from mcp.client.sse import sse_client

from app.config import settings

logger = structlog.get_logger(__name__)

# List of target MCP server base URLs
DEFAULT_MCP_SERVERS = [
    f"http://localhost:{getattr(settings, 'mcp_gmail_server_port', 8001)}",
    f"http://localhost:{getattr(settings, 'mcp_postgres_server_port', 8003)}",
]


class MCPClient:
    """Client for discovering and executing tools on MCP servers using official MCP Python SDK over SSE transport."""

    def __init__(self, server_urls: Optional[List[str]] = None):
        self.server_urls = server_urls or DEFAULT_MCP_SERVERS
        self._tool_to_server_map: Dict[str, str] = {}
        self.discovered_schemas: Dict[str, Dict[str, Any]] = {}
        self._last_discovery_time: float = 0.0

    async def initialize(self) -> Dict[str, Any]:
        """Perform discovery handshake across active servers."""
        return await self.discover_tools()

    async def discover_tools(self) -> Dict[str, Dict[str, Any]]:
        """
        Discover tools across all active MCP servers via official MCP SDK session list_tools().
        Returns a dictionary of tool_name -> tool_definition.
        """
        now = time.time()
        # Rate-limit discovery calls to at most once per 30 seconds when servers are unreachable
        if now - self._last_discovery_time < 30.0 and self.discovered_schemas:
            return self.discovered_schemas

        self._last_discovery_time = now
        discovered_tools: Dict[str, Dict[str, Any]] = {}
        self._tool_to_server_map.clear()

        for server_url in self.server_urls:
            sse_url = f"{server_url.rstrip('/')}/sse"
            try:
                async def _list_tools_task():
                    async with sse_client(sse_url) as (read_stream, write_stream):
                        async with ClientSession(read_stream, write_stream) as session:
                            await session.initialize()
                            res = await session.list_tools()
                            return res.tools

                tools = await asyncio.wait_for(_list_tools_task(), timeout=2.0)
                for t in tools:
                    t_name = t.name
                    t_dict = {
                        "name": t.name,
                        "description": t.description or "",
                        "inputSchema": t.inputSchema or {},
                    }
                    discovered_tools[t_name] = t_dict
                    self._tool_to_server_map[t_name] = server_url
                    logger.info("Discovered MCP tool via official SDK SSE", tool=t_name, server=server_url)
            except Exception as e:
                logger.debug("MCP server unreachable during discovery", server=server_url, error=str(e))

        self.discovered_schemas = discovered_tools
        return discovered_tools

    def validate_arguments_against_schema(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[str]:
        """Validate argument names, required parameters, and basic types against discovered MCP schema."""
        tool_def = self.discovered_schemas.get(tool_name)
        if not tool_def:
            return None
        
        schema = tool_def.get("inputSchema") or tool_def.get("parameters") or {}
        if not isinstance(schema, dict):
            return None

        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in arguments or arguments[field] is None:
                return f"Missing required parameter '{field}'"

        properties = schema.get("properties", {})
        if isinstance(properties, dict):
            for key, val in arguments.items():
                if key in properties and isinstance(properties[key], dict):
                    expected_type = properties[key].get("type")
                    if expected_type == "string" and not isinstance(val, str):
                        return f"Parameter '{key}' must be a string, got {type(val).__name__}"
                    elif expected_type in ["number", "integer"] and not isinstance(val, (int, float)):
                        return f"Parameter '{key}' must be a number, got {type(val).__name__}"
                    elif expected_type == "boolean" and not isinstance(val, bool):
                        return f"Parameter '{key}' must be a boolean, got {type(val).__name__}"
                    elif expected_type == "array" and not isinstance(val, list):
                        return f"Parameter '{key}' must be a list/array, got {type(val).__name__}"

        return None

    async def call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Executes a tool on its discovered MCP server over official MCP ClientSession over SSE.
        Performs pre-dispatch schema validation against discovered JSON schemas.
        Returns the response dict or None if MCP server call fails/unreachable.
        """
        server_url = self._tool_to_server_map.get(tool_name)

        if not server_url and (time.time() - self._last_discovery_time > 30.0):
            await self.discover_tools()
            server_url = self._tool_to_server_map.get(tool_name)

        if not server_url:
            logger.warning("Tool not found on any active MCP server", tool=tool_name)
            return None

        # Pre-dispatch JSON schema validation
        val_error = self.validate_arguments_against_schema(tool_name, arguments)
        if val_error:
            logger.warning("MCP pre-dispatch schema validation failed", tool=tool_name, error=val_error)
            return {
                "tool": tool_name,
                "status": "error",
                "error_type": "VALIDATION_ERROR",
                "error": f"MCP Schema Validation Error: {val_error}",
                "protocol": "mcp_schema_validation",
            }

        sse_url = f"{server_url.rstrip('/')}/sse"
        try:
            async def _call_tool_task():
                async with sse_client(sse_url) as (read_stream, write_stream):
                    async with ClientSession(read_stream, write_stream) as session:
                        await session.initialize()
                        call_res = await session.call_tool(tool_name, arguments)
                        if call_res.content and len(call_res.content) > 0:
                            raw_text = call_res.content[0].text
                            try:
                                obs_data = json.loads(raw_text)
                            except Exception:
                                obs_data = raw_text
                            return {"tool": tool_name, "observation": obs_data, "protocol": "mcp_sdk_sse"}
                        return {"tool": tool_name, "observation": {}, "protocol": "mcp_sdk_sse"}

            logger.info("Dispatching tool execution over MCP SDK SSE", tool=tool_name, server=sse_url)
            return await asyncio.wait_for(_call_tool_task(), timeout=10.0)
        except Exception as e:
            logger.warning("Failed to execute tool via MCP SDK SSE", tool=tool_name, error=str(e))
            return None


# Global singleton instance
mcp_client = MCPClient()

