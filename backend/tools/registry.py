"""
EduPilot AI Tool Registry.
Registers typed tools and dispatches execution.
"""

from typing import Any, Dict, List
from tools.university_tools import search_universities_tool, UniversitySearchInput
from tools.scholarship_tools import search_scholarships_tool, ScholarshipSearchInput
from tools.finance_tools import calculate_financial_breakdown_tool, FinancialBreakdownInput
from tools.document_tools import extract_transcript_data_tool, TranscriptExtractionInput
from tools.tavily_tools import search_tavily_web, TavilySearchInput


from tools.mcp_client import mcp_client


REGISTERED_TOOLS = {
    "tavily_search": {
        "name": "tavily_search",
        "description": "Perform live web search via Tavily API for current university rankings, fees, deadlines, and scholarships.",
        "input_schema": TavilySearchInput.model_json_schema(),
        "model_cls": TavilySearchInput,
        "handler": search_tavily_web,
    },
    "search_universities": {
        "name": "search_universities",
        "description": "Query verified university database for matching countries, tuition budget, CGPA requirements, and ranking.",
        "input_schema": UniversitySearchInput.model_json_schema(),
        "model_cls": UniversitySearchInput,
        "handler": search_universities_tool,
    },
    "search_scholarships": {
        "name": "search_scholarships",
        "description": "Search scholarships matching student CGPA eligibility, country, and merit criteria.",
        "input_schema": ScholarshipSearchInput.model_json_schema(),
        "model_cls": ScholarshipSearchInput,
        "handler": search_scholarships_tool,
    },
    "calculate_financial_breakdown": {
        "name": "calculate_financial_breakdown",
        "description": "Calculate tuition + living costs breakdown, INR currency conversion, monthly loan EMI, and ROI payback period.",
        "input_schema": FinancialBreakdownInput.model_json_schema(),
        "model_cls": FinancialBreakdownInput,
        "handler": calculate_financial_breakdown_tool,
    },
    "extract_transcript_data": {
        "name": "extract_transcript_data",
        "description": "Parse uploaded transcript or scorecard PDF to extract CGPA, IELTS, degree, and backlogs.",
        "input_schema": TranscriptExtractionInput.model_json_schema(),
        "model_cls": TranscriptExtractionInput,
        "handler": extract_transcript_data_tool,
    },
}


def get_tool_schemas() -> List[Dict[str, Any]]:
    """Return JSON schemas for all registered local tools and active MCP server-discovered schemas."""
    schemas = []
    registered_names = set(REGISTERED_TOOLS.keys())

    # 1. Add registered local tools (reconciling with discovered MCP schemas if available)
    discovered = getattr(mcp_client, "discovered_schemas", {}) or {}
    for tool in REGISTERED_TOOLS.values():
        mcp_tool = discovered.get(tool["name"])
        if mcp_tool and ("parameters" in mcp_tool or "inputSchema" in mcp_tool):
            params = mcp_tool.get("inputSchema", mcp_tool.get("parameters"))
            schemas.append({
                "name": tool["name"],
                "description": mcp_tool.get("description", tool["description"]),
                "parameters": params,
            })
        else:
            schemas.append({
                "name": tool["name"],
                "description": tool["description"],
                "parameters": tool["input_schema"],
            })

    # 2. Append newly discovered remote MCP schemas
    for name, mcp_tool in discovered.items():
        if name not in registered_names:
            schemas.append({
                "name": name,
                "description": mcp_tool.get("description", ""),
                "parameters": mcp_tool.get("inputSchema", mcp_tool.get("parameters", {})),
            })
    return schemas


async def execute_local_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Directly execute a local tool handler by name with argument validation.
    Used by MCP servers to handle server-side dispatch without circular client calls.
    """
    tool = REGISTERED_TOOLS.get(name)
    if not tool:
        return {"error": f"Tool '{name}' not found. Available tools: {list(REGISTERED_TOOLS.keys())}"}

    # Input Schema Validation
    validated_args = args
    if tool.get("model_cls"):
        try:
            model_cls = tool["model_cls"]
            validated_obj = model_cls(**args)
            validated_args = validated_obj.model_dump()
        except Exception as ve:
            return {"tool": name, "error": f"Invalid arguments for '{name}': {str(ve)}"}

    try:
        handler = tool["handler"]
        result = await handler(**validated_args)
        return {"tool": name, "observation": result, "protocol": "local_direct"}
    except Exception as e:
        return {"tool": name, "error": f"Execution error in '{name}': {str(e)}", "protocol": "local_direct"}


async def execute_tool(name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    """
    Execute a tool by name with arguments.
    First attempts execution via MCP server protocol (/tools/call).
    Falls back gracefully to direct typed local handler if MCP server is offline.
    """
    tool = REGISTERED_TOOLS.get(name)
    if not tool:
        # Check if tool is available via active MCP discovery
        if getattr(mcp_client, "discovered_schemas", None) and name in mcp_client.discovered_schemas:
            mcp_result = await mcp_client.call_mcp_tool(name, args)
            if mcp_result is not None:
                return mcp_result
        return {"error": f"Tool '{name}' not found. Available tools: {[s['name'] for s in get_tool_schemas()]}"}

    # Input Schema Validation
    validated_args = args
    if tool.get("model_cls"):
        try:
            model_cls = tool["model_cls"]
            validated_obj = model_cls(**args)
            validated_args = validated_obj.model_dump()
        except Exception as ve:
            return {"tool": name, "error": f"Invalid arguments for '{name}': {str(ve)}"}

    # 1. Primary path: MCP Server Protocol Invocation over HTTP
    mcp_result = await mcp_client.call_mcp_tool(name, validated_args)
    if mcp_result is not None:
        return mcp_result

    # 2. Fallback path: Direct local function handler
    return await execute_local_tool(name, validated_args)



