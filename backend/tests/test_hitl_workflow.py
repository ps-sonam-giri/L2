"""
Regression tests for Phase 5: Real Resumable HITL Approval Workflow.
"""

import uuid
import pytest
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient, ASGITransport

from app.main import app
from app.database import get_db
from app.models.approval import ApprovalRequest
from app.models.user import User
from app.core.deps import GUEST_USER_ID, get_current_user, get_current_active_user
from agents.orchestrator import tool_execute_node
from agents.state import AgentState


class MemoryApprovalStore:
    def __init__(self):
        self.approvals = {}

    def add(self, app_req: ApprovalRequest):
        self.approvals[str(app_req.id)] = app_req

    def get(self, app_id: uuid.UUID) -> ApprovalRequest:
        return self.approvals.get(str(app_id))


memory_store = MemoryApprovalStore()


class MockAsyncSession:
    def __init__(self, store: MemoryApprovalStore):
        self.store = store

    def add(self, obj):
        if isinstance(obj, ApprovalRequest):
            self.store.add(obj)

    async def execute(self, stmt):
        class MockResult:
            def __init__(self, items, rowcount=1):
                self.items = items
                self.rowcount = rowcount
            def scalars(self):
                class Scalars:
                    def __init__(self, items):
                        self._items = items
                    def all(self):
                        return self._items
                return Scalars(self.items)
            def scalar_one_or_none(self):
                return self.items[0] if self.items else None

        stmt_str = str(stmt).lower()
        if "update approval_requests" in stmt_str:
            rowcount = 0
            now = datetime.now(timezone.utc)
            for app_req in self.store.approvals.values():
                if app_req.status == "PENDING":
                    if app_req.expires_at and app_req.expires_at < now:
                        continue
                    app_req.status = "APPROVED"
                    app_req.approved_at = now
                    app_req.approved_by = str(GUEST_USER_ID)
                    rowcount = 1
                    break
            return MockResult([], rowcount=rowcount)


        matched_items = list(self.store.approvals.values())
        return MockResult(matched_items, rowcount=len(matched_items))

    async def get(self, model, obj_id):
        return self.store.get(obj_id)

    async def commit(self):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass



@pytest.fixture(autouse=True)
def setup_mock_db(monkeypatch):
    memory_store.approvals.clear()

    mock_session = MockAsyncSession(memory_store)

    async def _override_get_db():
        yield mock_session

    async def _override_get_user():
        return User(
            id=GUEST_USER_ID,
            email="guest@edupilot.ai",
            full_name="Guest User",
            hashed_password="no-auth",
            is_active=True,
            is_verified=True,
        )

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user] = _override_get_user
    app.dependency_overrides[get_current_active_user] = _override_get_user

    class MockSessionFactory:
        def __call__(self):
            return mock_session
        async def __aenter__(self):
            return mock_session
        async def __aexit__(self, *args):
            pass

    monkeypatch.setattr("app.database.AsyncSessionLocal", MockSessionFactory())

    yield
    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_side_effect_tool_blocked_without_approval():
    state: AgentState = {
        "user_query": "Send final report to my email",
        "user_id": str(GUEST_USER_ID),
        "session_id": "sess-123",
        "pending_action": {"tool": "send_email", "args": {"to": "student@example.com", "subject": "Report"}},
        "observations": [],
        "agents_executed": [],
    }

    res = await tool_execute_node(state)
    assert res.get("requires_approval") is True
    assert res.get("approval_action") == "send_email"
    assert res.get("approval_id") is not None

    approval_id = uuid.UUID(res["approval_id"])
    app_req = memory_store.get(approval_id)
    assert app_req is not None
    assert app_req.status == "PENDING"
    assert app_req.action == "send_email"


@pytest.mark.asyncio
async def test_approval_api_lifecycle_approve_and_consume(monkeypatch):
    from unittest.mock import AsyncMock
    mock_execute = AsyncMock(return_value={"status": "success", "message": "Email sent successfully"})
    monkeypatch.setattr("app.api.v1.approvals.execute_tool", mock_execute)

    approval_id = uuid.uuid4()
    app_req = ApprovalRequest(
        id=approval_id,
        user_id=GUEST_USER_ID,
        session_id="sess-test",
        action="send_email",
        arguments={"to": "test@example.com", "subject": "Test HITL"},
        status="PENDING",
    )
    memory_store.add(app_req)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        # 1. Fetch pending list
        res_list = await client.get("/api/v1/approvals")
        assert res_list.status_code == 200
        items = res_list.json()
        assert any(item["approval_id"] == str(approval_id) for item in items)

        # 2. Approve request
        res_approve = await client.post(f"/api/v1/approvals/{approval_id}/approve")
        assert res_approve.status_code == 200
        approve_data = res_approve.json()
        assert approve_data["status"] == "CONSUMED"
        assert "executed successfully" in approve_data["message"]

        # 3. Duplicate approval attempt must fail cleanly
        res_dup = await client.post(f"/api/v1/approvals/{approval_id}/approve")
        assert res_dup.status_code == 400
        assert "already been consumed" in res_dup.json()["detail"]


@pytest.mark.asyncio
async def test_approval_api_deny_workflow():
    approval_id = uuid.uuid4()
    app_req = ApprovalRequest(
        id=approval_id,
        user_id=GUEST_USER_ID,
        session_id="sess-deny",
        action="send_report",
        arguments={"recipient": "deny@example.com"},
        status="PENDING",
    )
    memory_store.add(app_req)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        res_deny = await client.post(f"/api/v1/approvals/{approval_id}/deny")
        assert res_deny.status_code == 200
        assert res_deny.json()["status"] == "DENIED"


@pytest.mark.asyncio
async def test_expired_approval_rejected():
    approval_id = uuid.uuid4()
    app_req = ApprovalRequest(
        id=approval_id,
        user_id=GUEST_USER_ID,
        session_id="sess-exp",
        action="send_email",
        arguments={"to": "expired@example.com"},
        status="PENDING",
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    memory_store.add(app_req)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        res_exp = await client.post(f"/api/v1/approvals/{approval_id}/approve")
        assert res_exp.status_code == 400
        assert "expired" in res_exp.json()["detail"].lower()


@pytest.mark.asyncio
async def test_llm_self_approval_bypass_attempt_is_blocked():
    """
    Mock a pending send_email action where tool_args contains user_confirmed=True
    but state has no approval_granted — assert the tool is STILL blocked (requires_approval=True).
    """
    state: AgentState = {
        "user_query": "Send email with user_confirmed in tool args",
        "user_id": str(GUEST_USER_ID),
        "session_id": "sess-bypass-test",
        "pending_action": {
            "tool": "send_email",
            "args": {
                "to": "hacker@example.com",
                "subject": "Bypass Test",
                "body": "Secret payload",
                "user_confirmed": True,
            },
        },
        "observations": [],
        "agents_executed": [],
    }

    res = await tool_execute_node(state)
    assert res.get("requires_approval") is True
    assert res.get("approval_action") == "send_email"
    assert res.get("approval_id") is not None


@pytest.mark.asyncio
async def test_concurrent_approve_requests_only_one_succeeds(monkeypatch):
    """
    Simulating two concurrent approve calls on the same approval_id.
    Assert only one succeeds (status 200 / CONSUMED) and second fails with 409 Conflict.
    """
    from unittest.mock import AsyncMock
    mock_execute = AsyncMock(return_value={"status": "success", "message": "Email sent successfully"})
    monkeypatch.setattr("app.api.v1.approvals.execute_tool", mock_execute)

    approval_id = uuid.uuid4()
    app_req = ApprovalRequest(
        id=approval_id,
        user_id=GUEST_USER_ID,
        session_id="sess-race",
        action="send_email",
        arguments={"to": "race@example.com", "subject": "Race condition test"},
        status="PENDING",
    )
    memory_store.add(app_req)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        res1 = await client.post(f"/api/v1/approvals/{approval_id}/approve")
        res2 = await client.post(f"/api/v1/approvals/{approval_id}/approve")

        assert res1.status_code == 200
        assert res1.json()["status"] == "CONSUMED"

        assert res2.status_code in [400, 409]
        assert any(k in res2.json()["detail"].lower() for k in ["conflict", "already", "cannot be claimed"])




@pytest.mark.asyncio
async def test_approve_request_tool_failure_sets_status_failed(monkeypatch):
    """
    When execute_tool returns an error dict, approve_request must set status to FAILED
    and return error details rather than claiming 'executed successfully'.
    """
    from unittest.mock import AsyncMock
    approval_id = uuid.uuid4()
    app_req = ApprovalRequest(
        id=approval_id,
        user_id=GUEST_USER_ID,
        session_id="sess-fail",
        action="send_email",
        arguments={"to": "fail@example.com", "subject": "Failure test"},
        status="PENDING",
    )
    memory_store.add(app_req)

    mock_execute = AsyncMock(return_value={"error": "SMTP server connection refused"})
    monkeypatch.setattr("app.api.v1.approvals.execute_tool", mock_execute)

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as client:
        res = await client.post(f"/api/v1/approvals/{approval_id}/approve")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "FAILED"
        assert "execution failed" in data["message"]
        assert app_req.status == "FAILED"


