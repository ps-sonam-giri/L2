"""
Unit tests for ReAct Agent Loop & Verifier Node.
"""

import pytest
from agents.verifier import verifier_node
from agents.state import AgentState


@pytest.mark.asyncio
async def test_verifier_node_cgpa_violation():
    state: AgentState = {
        "student_profile": {"cgpa": 6.5, "total_budget_usd": 30000},
        "recommended_universities": [
            {
                "name": "High Standard University",
                "min_cgpa": 8.0,
                "avg_tuition_usd_per_year": 15000,
            }
        ],
        "observations": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "CGPA Violation" in result["verifier_critique"]


@pytest.mark.asyncio
async def test_verifier_node_budget_violation():
    state: AgentState = {
        "student_profile": {"cgpa": 8.5, "total_budget_usd": 15000},
        "recommended_universities": [
            {
                "name": "Expensive University",
                "min_cgpa": 7.0,
                "avg_tuition_usd_per_year": 45000,
            }
        ],
        "observations": [],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is False
    assert "Budget Violation" in result["verifier_critique"]


@pytest.mark.asyncio
async def test_verifier_node_success():
    state: AgentState = {
        "student_profile": {"cgpa": 8.5, "total_budget_usd": 30000},
        "recommended_universities": [
            {
                "name": "TU Munich",
                "min_cgpa": 7.0,
                "avg_tuition_usd_per_year": 1000,
            }
        ],
        "observations": [{"observation": [{"name": "TU Munich"}]}],
    }

    result = await verifier_node(state)
    assert result["verifier_passed"] is True


@pytest.mark.asyncio
async def test_graph_loops_back_on_verifier_failure():
    """
    A verifier failure with turns remaining should route back to agent_decide.
    """
    from agents.orchestrator import route_after_verifier

    state = {
        "verifier_passed": False,
        "turn_count": 2,
        "max_turns": 6,
    }
    assert route_after_verifier(state) == "agent_decide"


@pytest.mark.asyncio
async def test_graph_ends_at_max_turns_even_if_verifier_fails():
    from agents.orchestrator import route_after_verifier

    state = {
        "verifier_passed": False,
        "turn_count": 6,
        "max_turns": 6,
    }
    assert route_after_verifier(state) == "end"


@pytest.mark.asyncio
async def test_graph_ends_when_verifier_passes():
    from agents.orchestrator import route_after_verifier

    state = {
        "verifier_passed": True,
        "turn_count": 3,
        "max_turns": 6,
    }
    assert route_after_verifier(state) == "end"


@pytest.mark.asyncio
async def test_agent_decide_node_injects_student_profile(monkeypatch):
    """Verify agent_decide_node reads student_profile and includes CGPA/budget in prompt."""
    from agents.orchestrator import agent_decide_node

    captured_prompts = []

    async def mock_ainvoke_llm(prompt, fast=False):
        captured_prompts.append(prompt)
        resp = '{"thought": "Searching unis", "action": "search_universities", "action_input": {"country": "Germany"}}'
        return resp, 100

    monkeypatch.setattr("agents.orchestrator.ainvoke_llm", mock_ainvoke_llm)

    state: AgentState = {
        "user_query": "Recommend Master's CS programs in Germany",
        "student_profile": {
            "cgpa": 8.7,
            "total_budget_usd": 25000,
            "target_degree": "Master of Science",
        },
        "turn_count": 0,
        "observations": [],
    }

    res = await agent_decide_node(state)

    assert len(captured_prompts) == 1
    assert "8.7" in captured_prompts[0]
    assert "25,000" in captured_prompts[0] or "25000" in captured_prompts[0]
    assert res["pending_action"]["tool"] == "search_universities"


@pytest.mark.asyncio
async def test_agent_decide_node_undergraduate_profile_preserves_class12(monkeypatch):
    """Verify production shape undergraduate profile (profile_type='undergraduate', class_12_percentage=92) is preserved in prompt."""
    from agents.orchestrator import agent_decide_node

    captured_prompts = []

    async def mock_ainvoke_llm(prompt, fast=False):
        captured_prompts.append(prompt)
        resp = '{"thought": "Searching bachelor unis", "action": "search_universities", "action_input": {"country": "USA"}}'
        return resp, 100

    monkeypatch.setattr("agents.orchestrator.ainvoke_llm", mock_ainvoke_llm)

    state: AgentState = {
        "user_query": "Recommend Bachelor CS programs",
        "student_profile": {
            "profile_type": "undergraduate",
            "class_12_percentage": 92.0,
            "sat_score": 1450,
            "total_budget_usd": 30000,
        },
        "turn_count": 0,
        "observations": [],
    }

    res = await agent_decide_node(state)

    assert len(captured_prompts) == 1
    assert "92" in captured_prompts[0]
    assert "1450" in captured_prompts[0]
    assert res["pending_action"]["tool"] == "search_universities"


@pytest.mark.asyncio
async def test_agent_decide_node_rejects_unregistered_tool_action(monkeypatch):
    """Verify action='university_agent' (prompt typo / unknown action) fails closed with execution error."""
    from agents.orchestrator import agent_decide_node

    async def mock_ainvoke_llm(prompt, fast=False):
        resp = '{"thought": "Calling agent", "action": "university_agent", "action_input": {"country": "Germany"}}'
        return resp, 100

    monkeypatch.setattr("agents.orchestrator.ainvoke_llm", mock_ainvoke_llm)

    state: AgentState = {
        "user_query": "Find universities",
        "student_profile": {"cgpa": 8.0},
        "turn_count": 0,
    }

    res = await agent_decide_node(state)

    assert res["verifier_passed"] is False
    assert res["pending_action"] is None
    assert "Execution Error" in res["message"]


@pytest.mark.asyncio
async def test_agent_decide_node_malformed_json_fail_closed(monkeypatch):
    """Verify non-JSON model response fails closed with verifier_passed=False and error message."""
    from agents.orchestrator import agent_decide_node

    async def mock_ainvoke_llm(prompt, fast=False):
        return "I am unable to decide at this time.", 50

    monkeypatch.setattr("agents.orchestrator.ainvoke_llm", mock_ainvoke_llm)

    state: AgentState = {
        "user_query": "Find scholarships",
        "student_profile": {"cgpa": 7.5},
        "turn_count": 0,
    }

    res = await agent_decide_node(state)

    assert res["verifier_passed"] is False
    assert res["pending_action"] is None
    assert "Execution Error" in res["message"]


@pytest.mark.asyncio
async def test_tool_execute_node_updates_state(monkeypatch):
    """Verify tool_execute_node runs target tool and appends observation to state."""
    from agents.orchestrator import tool_execute_node

    async def mock_execute_tool(name, args):
        return {"tool": name, "observation": [{"name": "TU Munich", "min_cgpa": 7.0, "avg_tuition_usd_per_year": 1000}]}

    monkeypatch.setattr("agents.orchestrator.execute_tool", mock_execute_tool)

    state: AgentState = {
        "pending_action": {"tool": "search_universities", "args": {"country": "Germany"}},
        "observations": [],
        "agents_executed": [],
    }

    res = await tool_execute_node(state)

    assert res["pending_action"] is None
    assert len(res["observations"]) == 1
    assert res["observations"][0]["tool"] == "search_universities"
    assert "search_universities" in res["agents_executed"]


@pytest.mark.asyncio
async def test_verifier_reflection_correction_cycle(monkeypatch):
    """
    Test full reflection cycle:
    1. Decision node receives verifier_critique in prompt when verifier_passed is False.
    2. LLM responds with corrected final_answer addressing critique.
    """
    from agents.orchestrator import agent_decide_node

    captured_prompts = []

    async def mock_ainvoke_llm(prompt, fast=False):
        captured_prompts.append(prompt)
        resp = '{"thought": "Correcting answer per verifier critique.", "action": "finish", "final_answer": "Corrected recommendation matching CGPA 8.0."}'
        return resp, 120

    monkeypatch.setattr("agents.orchestrator.ainvoke_llm", mock_ainvoke_llm)

    state: AgentState = {
        "user_query": "Recommend universities",
        "student_profile": {"cgpa": 8.0, "total_budget_usd": 20000},
        "verifier_passed": False,
        "verifier_critique": "CGPA Violation: Recommended university requires minimum CGPA 8.5, but student CGPA is 8.0.",
        "turn_count": 1,
        "observations": [],
    }

    res = await agent_decide_node(state)

    assert "PREVIOUS VERIFIER CRITIQUE" in captured_prompts[0]
    assert "CGPA Violation" in captured_prompts[0]
    assert "Corrected recommendation" in res["message"]


@pytest.mark.asyncio
async def test_compiled_graph_full_react_verifier_correction_loop(monkeypatch):
    """
    Full end-to-end compiled graph integration test:
    Executes get_workflow().ainvoke(...) through decide -> tool -> observe -> verifier critique -> corrected finish -> verifier pass -> END.
    """
    from agents.orchestrator import get_workflow

    llm_turn_calls = 0

    async def mock_ainvoke_llm(prompt, fast=False):
        nonlocal llm_turn_calls
        llm_turn_calls += 1

        if llm_turn_calls == 1:
            # Turn 1: Decide to search universities
            resp = '{"thought": "Searching universities for Germany", "action": "search_universities", "action_input": {"country": "Germany"}}'
        elif llm_turn_calls == 2:
            # Turn 2: Output answer with budget violation (tuition 40000 vs budget 20000)
            resp = '{"thought": "Finishing with recommendation", "action": "finish", "final_answer": "Recommend Expensive Uni with $40,000 tuition."}'
        else:
            # Turn 3: Receive verifier critique and correct final answer
            resp = '{"thought": "Correcting recommendation per budget critique", "action": "finish", "final_answer": "Corrected Executive Brief: Recommend TU Munich with $1,000 tuition."}'
        return resp, 100

    async def mock_execute_tool(name, args):
        return {
            "tool": name,
            "observation": [
                {"name": "Expensive Uni", "avg_tuition_usd_per_year": 40000.0, "min_cgpa": 7.0, "eligible": True},
                {"name": "TU Munich", "avg_tuition_usd_per_year": 1000.0, "min_cgpa": 7.0, "eligible": True},
            ],
        }

    monkeypatch.setattr("agents.orchestrator.ainvoke_llm", mock_ainvoke_llm)
    monkeypatch.setattr("agents.orchestrator.execute_tool", mock_execute_tool)

    initial_state: AgentState = {
        "user_query": "Recommend CS programs in Germany under 20k budget",
        "student_profile": {"cgpa": 8.5, "total_budget_usd": 20000},
        "turn_count": 0,
        "max_turns": 6,
        "pending_action": None,
        "observations": [],
        "recommended_universities": [],
        "verifier_passed": True,
        "verifier_critique": "",
        "agents_executed": [],
        "total_tokens_used": 0,
    }

    workflow = get_workflow()
    final_state = await workflow.ainvoke(initial_state)

    # Validate complete loop trace
    assert llm_turn_calls == 3
    assert final_state["verifier_passed"] is True
    assert "search_universities" in final_state["agents_executed"]
    assert "orchestrator_agent" in final_state["agents_executed"]
    assert "TU Munich" in final_state["message"]


@pytest.mark.asyncio
async def test_hitl_permission_gate_for_side_effect_tools():
    """
    Test that side-effect MCP tools (e.g. send_email) are blocked without explicit HITL approval,
    and execute when approval is granted.
    """
    from agents.orchestrator import tool_execute_node

    # 1. Unapproved call -> Blocked
    unapproved_state: AgentState = {
        "pending_action": {"tool": "send_email", "args": {"to": "student@example.com", "subject": "Test"}},
        "observations": [],
        "agents_executed": [],
    }

    res_blocked = await tool_execute_node(unapproved_state)
    assert res_blocked["requires_approval"] is True
    assert res_blocked["approval_action"] == "send_email"
    assert res_blocked["observations"][0]["status"] == "blocked"
    assert "Permission Denied" in res_blocked["observations"][0]["observation"]

    # 2. Approved call -> Executes
    approved_state: AgentState = {
        "pending_action": {"tool": "send_email", "args": {"to": "student@example.com", "subject": "Test"}},
        "approval_granted": True,
        "observations": [],
        "agents_executed": [],
    }

    res_approved = await tool_execute_node(approved_state)
    assert res_approved.get("requires_approval") is not True
    assert len(res_approved["observations"]) == 1
    assert res_approved["observations"][0].get("status") != "blocked"

