"""
Regression tests for Phase 6: Typed Database & Network Errors and Phase 8: MCP Safety & Schema Validation.
"""

import pytest
from tools.university_tools import _search_local_db_universities
from tools.scholarship_tools import _search_local_db_scholarships
from tools.mcp_client import mcp_client


@pytest.mark.asyncio
async def test_database_failure_returns_typed_error_not_empty_results(monkeypatch):
    """
    Database outages MUST return a typed DATABASE_ERROR response instead of silent empty list [].
    """
    class FailingSessionContext:
        async def __aenter__(self):
            raise RuntimeError("PostgreSQL connection refused")
        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass

    monkeypatch.setattr("app.database.AsyncSessionLocal", FailingSessionContext)

    uni_res = await _search_local_db_universities(country="Germany")
    assert isinstance(uni_res, dict)
    assert uni_res.get("status") == "error"
    assert uni_res.get("error_type") == "DATABASE_ERROR"
    assert "Database unavailable" in uni_res.get("message")

    schol_res = await _search_local_db_scholarships(country="Germany")
    assert isinstance(schol_res, dict)
    assert schol_res.get("status") == "error"
    assert schol_res.get("error_type") == "DATABASE_ERROR"



def test_mcp_pre_dispatch_schema_validation():
    """
    MCP tool call with missing required arguments or invalid types MUST fail pre-dispatch validation.
    """
    mcp_client.discovered_schemas = {
        "send_email": {
            "name": "send_email",
            "inputSchema": {
                "type": "object",
                "required": ["to", "subject"],
                "properties": {
                    "to": {"type": "string"},
                    "subject": {"type": "string"},
                    "priority": {"type": "number"},
                }
            }
        }
    }

    # Missing required 'subject' field
    err1 = mcp_client.validate_arguments_against_schema("send_email", {"to": "student@example.com"})
    assert err1 is not None
    assert "Missing required parameter 'subject'" in err1

    # Wrong type for 'priority' (string instead of number)
    err2 = mcp_client.validate_arguments_against_schema("send_email", {"to": "a@b.com", "subject": "Hi", "priority": "high"})
    assert err2 is not None
    assert "must be a number" in err2

    # Valid arguments
    err_valid = mcp_client.validate_arguments_against_schema("send_email", {"to": "a@b.com", "subject": "Hi", "priority": 1.0})
    assert err_valid is None
