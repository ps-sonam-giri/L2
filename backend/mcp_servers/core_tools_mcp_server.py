"""
EduPilot AI – Core Tools MCP Server.
Runs an independent Model Context Protocol (MCP) server exposing university, scholarship,
finance, and document tools for AI agents using the official MCP Python SDK and SSE transport.

Run standalone:
    python -m mcp_servers.core_tools_mcp_server
"""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import uvicorn
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Mount, Route

import mcp.types as types
from mcp.server import Server
from mcp.server.sse import SseServerTransport

# Ensure backend root is on sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import settings
from tools.registry import execute_local_tool, get_tool_schemas

# Official MCP Server instance
mcp_server = Server("EduPilot Core Tools MCP Server")


@mcp_server.list_tools()
async def handle_list_tools() -> List[types.Tool]:
    """Returns all available core domain MCP tools registered in tools/registry.py as MCP Tool objects."""
    schemas = get_tool_schemas()
    tools: List[types.Tool] = []
    for s in schemas:
        tools.append(
            types.Tool(
                name=s["name"],
                description=s.get("description", ""),
                inputSchema=s.get("parameters", {"type": "object", "properties": {}}),
            )
        )
    return tools


@mcp_server.call_tool()
async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[types.TextContent]:
    """Executes core tool via official MCP Server call_tool handler."""
    res = await execute_local_tool(name, arguments or {})
    text_content = json.dumps(res) if isinstance(res, (dict, list)) else str(res)
    return [types.TextContent(type="text", text=text_content)]


# SSE Transport setup
sse = SseServerTransport("/messages/")


async def handle_sse(scope, receive, send):
    async with sse.connect_sse(scope, receive, send) as (read_stream, write_stream):
        await mcp_server.run(read_stream, write_stream, mcp_server.create_initialization_options())
    return Response()


async def sse_endpoint(request: Request) -> Response:
    return await handle_sse(request.scope, request.receive, request._send)


async def health_check(request: Request) -> JSONResponse:
    return JSONResponse({
        "status": "active",
        "server": "EduPilot Core Tools MCP Server",
        "port": getattr(settings, "mcp_postgres_server_port", 8003),
        "tools_count": len(get_tool_schemas()),
        "protocol": "Model Context Protocol SDK / SSE",
    })


routes = [
    Route("/health", endpoint=health_check, methods=["GET"]),
    Route("/sse", endpoint=sse_endpoint, methods=["GET"]),
    Mount("/messages", app=sse.handle_post_message),
]

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
]

app = Starlette(routes=routes, middleware=middleware)

if __name__ == "__main__":
    port = getattr(settings, "mcp_postgres_server_port", 8002)
    print(f"Starting EduPilot Core Tools MCP Server (MCP SDK / SSE) on http://localhost:{port}...")
    uvicorn.run(app, host="0.0.0.0", port=port)

