"""
EduPilot AI – Model Context Protocol (MCP) Client Module.

Provides discovery and JSON-RPC/HTTP execution primitives to invoke tools
registered on external or local MCP servers over standard endpoints.
"""

import time
from typing import Any, Dict, List, Optional
import httpx
import structlog
from app.config import settings

logger = structlog.get_logger(__name__)

# List of target MCP server base URLs
DEFAULT_MCP_SERVERS = [
    f"http://localhost:{getattr(settings, 'mcp_gmail_server_port', 8001)}",
    f"http://localhost:{getattr(settings, 'mcp_postgres_server_port', 8003)}",
]


class MCPClient:
    """Client for discovering and executing tools on MCP servers via Model Context Protocol JSON-RPC 2.0 endpoints."""

    def __init__(self, server_urls: Optional[List[str]] = None):
        self.server_urls = server_urls or DEFAULT_MCP_SERVERS
        self._tool_to_server_map: Dict[str, str] = {}
        self.discovered_schemas: Dict[str, Dict[str, Any]] = {}
        self._last_discovery_time: float = 0.0

    async def initialize(self) -> Dict[str, Any]:
        """Perform formal MCP JSON-RPC 2.0 initialize protocol handshake with active servers."""
        init_results = {}
        async with httpx.AsyncClient(timeout=0.5) as client:
            for server_url in self.server_urls:
                try:
                    payload = {
                        "jsonrpc": "2.0",
                        "id": 0,
                        "method": "initialize",
                        "params": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {},
                            "clientInfo": {"name": "EduPilotAI-MCPClient", "version": "1.0.0"},
                        },
                    }
                    resp = await client.post(f"{server_url}/mcp", json=payload)
                    if resp.status_code == 200:
                        init_results[server_url] = resp.json().get("result", {})
                except Exception as e:
                    logger.debug("Initialize handshake failed", server=server_url, error=str(e))
        return init_results

    async def discover_tools(self) -> Dict[str, Dict[str, Any]]:
        """
        Discover tools across all active MCP servers via JSON-RPC 'tools/list'.
        Returns a dictionary of tool_name -> tool_definition.
        """
        now = time.time()
        # Rate-limit discovery calls to at most once per 30 seconds when servers are unreachable
        if now - self._last_discovery_time < 30.0 and self.discovered_schemas:
            return self.discovered_schemas

        self._last_discovery_time = now
        await self.initialize()
        discovered_tools: Dict[str, Dict[str, Any]] = {}
        self._tool_to_server_map.clear()

        async with httpx.AsyncClient(timeout=0.5) as client:
            for server_url in self.server_urls:
                try:
                    # Attempt formal JSON-RPC 2.0 initialization & tool list
                    jsonrpc_payload = {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "method": "tools/list",
                        "params": {},
                    }
                    resp = await client.post(f"{server_url}/mcp", json=jsonrpc_payload)
                    if resp.status_code == 200 and "result" in resp.json():
                        tools = resp.json()["result"].get("tools", [])
                    else:
                        # Fallback REST endpoint
                        resp = await client.get(f"{server_url}/tools/list")
                        tools = resp.json().get("tools", []) if resp.status_code == 200 else []

                    for t in tools:
                        name = t.get("name")
                        if name:
                            discovered_tools[name] = t
                            self._tool_to_server_map[name] = server_url
                            logger.info("Discovered MCP tool via JSON-RPC 2.0", tool=name, server=server_url)
                except Exception as e:
                    logger.debug("MCP server unreachable during discovery", server=server_url, error=str(e))

        self.discovered_schemas = discovered_tools
        return discovered_tools

    async def call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Executes a tool on its discovered MCP server over formal JSON-RPC 2.0 protocol endpoint /mcp.
        Returns the response dict or None if MCP server call fails/unreachable.
        """
        server_url = self._tool_to_server_map.get(tool_name)

        # If not yet mapped, attempt discovery if not attempted recently
        if not server_url and (time.time() - self._last_discovery_time > 30.0):
            await self.discover_tools()
            server_url = self._tool_to_server_map.get(tool_name)

        if not server_url:
            logger.warning("Tool not found on any active MCP server", tool=tool_name)
            return None

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                jsonrpc_payload = {
                    "jsonrpc": "2.0",
                    "id": 100,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": arguments},
                }
                logger.info("Dispatching tool execution over Model Context Protocol (JSON-RPC 2.0)", tool=tool_name, server=f"{server_url}/mcp")
                resp = await client.post(f"{server_url}/mcp", json=jsonrpc_payload)
                if resp.status_code == 200:
                    res_json = resp.json()
                    if "result" in res_json:
                        raw_result = res_json["result"].get("raw", res_json["result"])
                        return {"tool": tool_name, "observation": raw_result, "protocol": "mcp_jsonrpc_2.0"}
                    elif "error" in res_json:
                        return {"tool": tool_name, "error": res_json["error"].get("message"), "protocol": "mcp_jsonrpc_2.0"}
                
                # Fallback REST dispatch
                payload = {"tool": tool_name, "arguments": arguments}
                resp_rest = await client.post(f"{server_url}/tools/call", json=payload)
                if resp_rest.status_code == 200:
                    return {"tool": tool_name, "observation": resp_rest.json(), "protocol": "mcp_rest_fallback"}
                return {"tool": tool_name, "error": f"MCP HTTP {resp_rest.status_code}", "protocol": "mcp"}
        except Exception as e:
            logger.warning("Failed to execute tool via MCP endpoint", tool=tool_name, error=str(e))
            return None


# Global singleton instance
mcp_client = MCPClient()
