## Executive Summary

EduPilot AI addresses a useful, appropriately scoped problem: helping students research universities, scholarships, budgets, documents, and application planning through a tool-using conversational system. The active orchestrator contains a genuine model-mediated ReAct-shaped loop with structured decisions, tool execution, observations, bounded turns, and a deterministic verifier. Those are meaningful L2 foundations.

The submission does not yet provide reliable evidence of a working L2 agent. The full test suite cannot be collected in the reviewed environment, the checked-in “13 passed” transcript references test files absent from this repository, and there is no saved end-to-end agent/MCP/correction trace. More critically, the Core Tools MCP server calls the MCP-aware registry, which can rediscover and call the same server recursively. The README also presents seven autonomous agents even though the active LangGraph contains only `agent_decide`, `tool_execute`, and `verifier`; the specialist agent modules are not graph nodes. A resubmission is required after runtime, MCP, verification, security, and evidence gaps are repaired.

## Scorecard

| Section | Score | Evidence Status | Notes |
| --- | ---: | --- | --- |
| Idea fit and L2 alignment | 9/10 | Verified | Strong user problem that benefits from runtime selection among research, scholarship, finance, and document tools. |
| LLM understanding and prompt design | 7/10 | Partially verified | Structured ReAct JSON and provider fallback exist, but malformed output fails open to `finish`, chat history is stored but unused by the prompt, and documentation misstates the configured Gemini model. |
| MCP or tool architecture | 5/15 | Partially verified | Separate HTTP client/server and list/call schemas exist, but the server dispatch path is circular, the official MCP SDK is declared but unused, initialization/session semantics are not used by the client, and local fallback masks MCP failure. |
| Agentic loop and decision-making | 13/20 | Partially verified | The central model can choose tools dynamically and observe results in a bounded LangGraph loop. No end-to-end test proves that behavior, and the advertised specialist agents are not wired into the graph. |
| Tool integrations and data handling | 6/10 | Partially verified | Five typed tools and network timeouts exist. Several fields lack range constraints; university/scholarship tools ignore important eligibility inputs; document extraction accepts arbitrary paths; financial assumptions are hardcoded. |
| Reflection and evaluation | 5/10 | Partially verified | The verifier checks degree, CGPA, budget, citations, and some grounding, then can re-plan. It can also pass empty/failed answers, and the displayed “evaluation metrics” have inflated default baselines rather than rigorous evaluation. |
| Code quality, maintainability, security | 5/10 | Partially verified | Modules are separated and typed in places, but dead/stale architecture, swallowed exceptions, insecure defaults, missing ownership checks, and unused HITL state reduce production readiness. |
| Testing, demo evidence, reproducibility | 3/10 | Partially verified | Backend compilation and 7 isolated verifier tests passed. Full `pytest` failed at collection; frontend build was unavailable; demo evidence is inconsistent with repository contents. |
| Learner explainability readiness | 2/5 | Partially verified | Documentation is extensive but materially diverges from the implementation and calls an implementation plan completed architecture. |

## What Works Well

- **Verified — real central decision schema:** `ReActDecisionModel` defines `thought`, `action`, `action_input`, and `final_answer`, while the prompt supplies tool schemas and prior observations (`backend/agents/orchestrator.py:22-26`, `32-81`, `116-132`).
- **Verified — actual decide/act/observe graph shape:** a selected tool is executed, its result is appended as an observation, and the graph returns to model decision-making (`backend/agents/orchestrator.py:204-232`, `259-294`). The six-turn limit and verifier retry route provide bounded stopping (`backend/agents/orchestrator.py:235-256`, `450-478`).
- **Verified — explicit typed tool catalogue:** five tools expose Pydantic-generated input schemas through a central registry (`backend/tools/registry.py:17-65`, `78-86`).
- **Verified — useful deterministic reflection checks:** the verifier checks degree-level mismatch, CGPA eligibility, budget violations, web citation presence, and observed university names (`backend/agents/verifier.py:223-283`, `331-363`, `388-420`). It returns critiques into the next decision prompt (`backend/agents/verifier.py:441-469`; `backend/agents/orchestrator.py:114-122`, `248-256`).
- **Verified — resilience primitives:** Gemini calls have bounded retries/timeouts; Groq, Ollama, Tavily, and MCP calls handle failures without exposing configured secrets (`backend/agents/llm.py:42-140`; `backend/tools/tavily_tools.py:30-88`; `backend/tools/mcp_client.py:37-108`).
- **Verified — some runnable static/unit evidence:** `python -m compileall -q .` passed in `backend`. With `DEBUG=true`, seven verifier-focused tests passed in 0.05 seconds.

## Critical Gaps and Loopholes

### 1. The submitted execution evidence is not reproducible

**Finding:** The full test command does not reach execution, and the committed demo transcript does not describe this checkout's suite.

**Evidence:** `python -m pytest -q` stopped with six collection errors, including missing `sqlalchemy`, `structlog`, and `reportlab`, plus a `DEBUG=release` settings validation failure. `docs/demo/test_run.txt:14-20` names `test_mcp_servers.py`, `test_rag_evaluator.py`, `test_scholarship_tools.py`, and `test_university_tools.py`, none of which exist. Conversely, the repository currently contains tests not represented by that transcript. `README.md:150-185` assumes a pre-existing `backend/venv` and does not include environment creation, dependency installation, or frontend installation.

**Why it matters for L2:** A static ReAct-looking implementation is insufficient. L2 requires observable model decisions, tool calls, observations, reflection, and final synthesis.

**Example fix:** Add clean-machine setup commands (`python -m venv`, `pip install -r`, `.env` creation, `npm ci`), pin a supported Python version, add a configuration fixture, run CI from a clean environment, and replace the transcript with output generated from the exact committed tests. Save the required JSONL traces rather than a manually curated pass list.

### 2. The Core Tools MCP execution path can call itself recursively

**Finding:** The Core Tools server invokes `execute_tool`, but `execute_tool` first invokes the global MCP client. When the server is discovered as the owner of that same tool, a `/mcp` call can trigger another `/mcp` call to itself.

**Evidence:** `backend/mcp_servers/core_tools_mcp_server.py:23`, `70-76`, and `106-128` delegate server-side calls to `tools.registry.execute_tool`. That function attempts `mcp_client.call_mcp_tool` before its local handler (`backend/tools/registry.py:68-99`). The client discovers port 8003 and dispatches back to `/mcp` (`backend/tools/mcp_client.py:15-19`, `66-108`).

**Why it matters for L2:** This breaks the claimed tool-server boundary and may cause nested self-requests, timeouts, and confusing local fallbacks rather than one clean MCP execution.

**Example fix:** Split server-side handlers from client-side dispatch. The MCP server must validate and call a local handler registry directly; only the agent client should perform discovery and remote invocation. Prefer the installed MCP SDK with a supported transport and lifecycle. Add a live integration test proving one request produces exactly one handler call.

### 3. MCP compliance and discovery are overstated

**Finding:** The code implements a custom JSON-RPC subset labeled MCP, but the client does not initialize a session and the declared `mcp>=1.0.0` package is not imported. The model receives local registry schemas, not schemas discovered from the server.

**Evidence:** `backend/requirements.txt:24` declares `mcp`, while repository search found no SDK primitives such as `ClientSession`, `FastMCP`, or an MCP transport. `agent_decide_node` calls `get_tool_schemas()` (`backend/agents/orchestrator.py:116-120`), whereas `discover_tools()` is only invoked opportunistically during execution (`backend/tools/mcp_client.py:29-80`). Direct local execution is silently accepted when MCP is offline (`backend/tools/registry.py:88-99`).

**Why it matters for L2:** A JSON-RPC endpoint with MCP method names is not sufficient evidence of a correctly connected MCP client/server system. Silent fallback also makes demonstrations unable to prove which boundary was exercised.

**Example fix:** Use an official MCP server/client implementation, initialize the connection, obtain `tools/list`, translate those discovered schemas into the policy prompt, and make the trace identify the selected server/transport. Keep fallback explicit and disabled in MCP compliance tests.

### 4. “Seven autonomous agents” is not the active runtime architecture

**Finding:** Specialist modules exist, but none is imported or added as a node by the active orchestrator. `agents_executed` can still report names inferred from query keywords, so the UI/log can suggest execution that did not occur.

**Evidence:** `build_workflow()` adds only `agent_decide`, `tool_execute`, and `verifier` (`backend/agents/orchestrator.py:259-294`). Repository references show specialist functions only in their own files. On `finish`, lines `142-159` infer `university_agent`, `scholarship_agent`, or `finance_agent` from keywords even without calling those functions. The initial state unconditionally records `profile_agent` (`backend/agents/orchestrator.py:450-473`). `README.md:26-35`, `83-89` claims seven autonomous agents and refers to missing `backend/agents/country_rec_agent.py`.

**Why it matters for L2:** Execution telemetry and documentation must reflect real runtime behavior. Existing but disconnected files earn no agentic credit.

**Example fix:** Either wire specialist nodes into the graph and test their conditional execution, or describe the product accurately as one ReAct agent with domain tools. Record execution from actual node/tool events only.

### 5. Model parsing and verification fail open

**Finding:** Invalid or unavailable LLM output can become a successful `finish`; verification does not require a useful final answer or observations.

**Evidence:** JSON extraction returns `{}` on failure (`backend/agents/llm.py:143-157`). The decision model defaults `action` to `finish`, and the exception path also defaults to `finish` (`backend/agents/orchestrator.py:22-26`, `124-138`). Ollama failure returns text beginning `[LLM unavailable...]` (`backend/agents/llm.py:124-140`), which can become the final message. The verifier only applies most message checks when content exists and can pass with empty recommendations/observations (`backend/agents/verifier.py:187-207`, `288-420`, `462-469`). No test invokes `agent_decide_node`, `tool_execute_node`, or a full graph run with a mocked decision sequence.

**Why it matters for L2:** A reliable agent must distinguish “finished” from “failed to parse/execute.” Otherwise a transport/model failure is reported as a verified answer.

**Example fix:** Require a discriminated action schema, reject empty parses, retry/repair malformed JSON, validate tool names, and emit a distinct terminal error after bounded recovery. Require factual recommendation answers to have supporting observations, and add a test where reflection demonstrably changes the answer.

### 6. Evaluation scores are presented more confidently than their method supports

**Finding:** The displayed answer relevancy and faithfulness percentages have high default floors and weak lexical checks.

**Evidence:** Relevancy starts at 0.70 before overlap; faithfulness starts at 0.95 and only drops to a 0.75 base under limited conditions (`backend/app/core/rag_evaluator.py:18-47`). The UI-bound answer labels scores of at least 90% as “Grounded (No Hallucinations),” despite no claim-level entailment check. The verifier citation rule accepts any URL anywhere in the response (`backend/agents/verifier.py:335-363`).

**Why it matters for L2:** Cosmetic metrics can conceal hallucinations and do not constitute a credible evaluation pass.

**Example fix:** Build a scenario dataset with expected tool selection and supported claims, score claim-to-observation entailment, test unsupported entities/numbers, report calibration limitations, and avoid “No Hallucinations” labels from lexical overlap.

### 7. Tool contracts and security boundaries need hardening

**Finding:** Several tool inputs are described but not constrained, and sensitive actions/resources lack appropriate authorization boundaries.

**Evidence:** Tool schema fields lack numeric bounds and enumerations (`backend/tools/university_tools.py:15-20`; `backend/tools/scholarship_tools.py:14-18`; `backend/tools/finance_tools.py:9-17`; `backend/tools/tavily_tools.py:14-17`). University search ignores `min_cgpa`, defaults missing country to Germany, and returns web titles rather than verified database records (`backend/tools/university_tools.py:23-54`). Scholarship search ignores `cgpa` (`backend/tools/scholarship_tools.py:21-48`). Document extraction accepts any model-supplied filesystem path and returns text preview (`backend/tools/document_tools.py:10-25`, `44-52`). Report email lookup checks only report ID, not `Report.user_id`, then sends to a caller-supplied recipient (`backend/app/api/v1/reports.py:188-212`). HITL fields exist only in state (`backend/agents/state.py:48-51`) and no approval gate uses them.

**Why it matters for L2:** Typed-looking schemas without constraints do not prevent invalid requests. Model-controlled file access, missing object ownership, and unapproved email dispatch are production security gaps.

**Example fix:** Add `ge`/`le`, enums, and normalization; enforce eligibility filters; resolve uploads against an allowlisted directory; verify `Report.user_id == current_user.id`; restrict recipients according to product policy; implement and test an approval interrupt before side effects.

## Rulebook Compliance

- **LLM policy layer:** Met (static code); live behavior not verified
- **MCP/tool server:** Partial
- **Tool discovery/listing:** Partial
- **Dynamic tool choice:** Partial — implemented, not demonstrated end to end
- **Tool call and observation loop:** Partial — implemented, not demonstrated end to end
- **Reflection/evaluation pass:** Partial
- **Final answer grounded in fetched data:** Not verified
- **Runnable setup and demo evidence:** Missing

## Recommended Fix Plan

### 1. Must fix before passing L2

1. Make the project reproducible from a clean checkout and add CI for backend tests plus frontend type/build checks.
2. Remove the MCP server-to-client recursion. Use a real MCP lifecycle/transport, server-local handler dispatch, discovered schemas, and a live integration trace.
3. Add deterministic end-to-end tests with a mocked LLM: one single-tool request, one multi-tool request, invalid JSON recovery, unknown tool, partial/error observation, max-turn exit, and verifier-triggered correction.
4. Fail closed on invalid/unavailable model output and require observations for factual recommendation claims.
5. Replace stale demo evidence and inaccurate “seven autonomous agents” claims with traces and documentation that match the exact runtime.
6. Fix report ownership, restrict document paths, and implement approval before email or other side effects.

### 2. Should fix for stronger practitioner quality

1. Add real schema constraints and make tool implementations honor all eligibility inputs.
2. Replace lexical “faithfulness” percentages with benchmarked claim-grounding evaluation and clearly state limitations.
3. Use chat history in the decision prompt or remove the unused state field.
4. Stop swallowing persistence/report exceptions; log structured, actionable failure events.
5. Align model names, service ports, missing files, dependency/setup commands, and architecture diagrams across README and manual.

### 3. Stretch improvements

1. Add prompt-injection handling for untrusted web/tool observations and permission scopes per tool.
2. Add retries with backoff only for safe idempotent network calls, plus correlation IDs and latency metrics.
3. Add a small versioned evaluation set measuring tool selection, argument correctness, grounded completion, and cost/latency.

## Final Mentor Recommendation

The central code demonstrates enough understanding to be recoverable: there is a real structured decision loop, tool observation state, and a verifier retry route. However, the current submission does not prove runnable end-to-end agent behavior, and the MCP self-dispatch defect undermines the claimed server/client execution path. Documentation and demo evidence materially overstate what is wired and tested. Re-review after the must-fix items are implemented and accompanied by fresh, repository-matching traces.
