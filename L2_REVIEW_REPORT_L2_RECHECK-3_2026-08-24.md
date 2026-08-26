## Executive Summary

EduPilot AI is a study-abroad copilot with a LangGraph ReAct loop, structured LLM decisions, multiple typed tools, MCP-style discovery and dispatch, profile-aware grounding, and a deterministic verifier. The latest revision directly addresses the previous review: it removes fabricated tuition/CGPA/scholarship values, fixes undergraduate profile selection, aligns the recommendation prompt with the executable tool name, rejects unsupported actions, makes discovered MCP tools executable, and adds a compiled-graph correction-loop test.

The pass is not unconditional production approval: missing requirements are still converted to `eligible=True`, GPA scales are conflated, the verifier can pass a numeric claim that contradicts an observation when it remains under budget, and the displayed faithfulness evaluator has a hard 0.70 floor. These issues must be fixed before the system's eligibility or grounding labels can be trusted by real students.

## Scorecard

| Section | Score | Evidence Status | Notes |
| --- | ---: | --- | --- |
| Idea fit and L2 alignment | 9/10 | Verified | Clear user problem that benefits from dynamic research, finance, scholarship, and document tools. |
| LLM understanding and prompt design | 8/10 | Verified with gaps | Structured decisions, fail-closed parsing, executable allowlist, critique feedback, and grounded-final-answer rules exist. Action remains a free string and displayed evaluation can overstate quality. |
| MCP or tool architecture | 12/15 | Partially verified | Initialize/list/call, schema reconciliation, remote dispatch, local fallback, standalone servers, and tests are present. It is a custom HTTP implementation rather than use of the declared SDK and lacks side-effect permission filtering. |
| Agentic loop and decision-making | 18/20 | Verified | Runtime model-mediated decide → act → observe → repeat/finish is bounded and a compiled graph test demonstrates verifier rejection and correction. |
| Tool integrations and data handling | 6/10 | Partially verified | Invented facts were removed and contradiction tests pass. Unknown requirements still become eligible, extraction is regex-fragile, and GPA scale/currency semantics are incomplete. |
| Reflection and evaluation | 6/10 | Partially verified | The verifier causes a real correction loop, but it does not compare each answer claim to the exact observed value; the separate faithfulness metric always scores non-empty answers at least 0.70. |
| Code quality, maintainability, security | 8/10 | Partially verified | Modular typed code, bounded execution, path containment, ownership checks, and clean compilation. Broad exception swallowing and unused HITL fields remain; discovered email is executable without an agent permission gate. |
| Testing, demo evidence, reproducibility | 9/10 | Verified for backend | 44 backend tests pass; new tests cover source contradictions, real UG payload shape, unknown action, and compiled graph correction. Frontend build and real external-service run were not verified here. |
| Learner explainability readiness | 4/5 | Verified with minor gaps | README/manual now match the three-node ReAct architecture and configured model; some production claims remain stronger than the evidence. |

## Progress Since RECHECK-2

| Previous finding | Current status | Evidence |
| --- | --- | --- |
| Manufactured tuition, CGPA, award, and eligibility values | **Core integrity issue resolved** | Parsers now return source-stated values or `None` (`backend/tools/university_tools.py:18-56`, `135-153`; `backend/tools/scholarship_tools.py:17-55`, `123-137`). Contradiction tests verify USD 50,000/CGPA 9.0 and USD 1,000/CGPA 9.0 are preserved (`backend/tests/test_university_tools.py:65-89`; `backend/tests/test_scholarship_tools.py:60-84`). |
| Undergraduate fields removed before prompting | **Resolved** | Canonical profile type is used in the decision node and run entry point (`backend/agents/orchestrator.py:21`, `91-105`, `383-387`). Production-shape Class 12 regression test exists (`backend/tests/test_agent_loop.py:139-169`). |
| Prompt named nonexistent `university_agent`; arbitrary actions accepted | **Resolved** | Prompt names `search_universities`, and all successful parses are checked against the live tool allowlist (`backend/agents/orchestrator.py:55-58`, `147-170`). Unknown-action regression test exists (`backend/tests/test_agent_loop.py:173-192`). |
| No complete graph correction test | **Resolved** | The compiled graph test executes decision, tool observation, invalid finish, verifier critique, corrected finish, verifier pass, and END (`backend/tests/test_agent_loop.py:277-336`). |
| MCP schemas could be advertised but not executed | **Substantially resolved** | Discovered schemas reconcile local contracts and remote-only names dispatch through `call_mcp_tool` (`backend/tools/registry.py:56-87`, `117-148`). |
| HITL/email and documentation inconsistencies | **Documentation resolved; HITL unresolved** | README diagrams/model now match runtime (`README.md:25-38`, `43-79`, `118`). HITL fields remain unused (`backend/agents/state.py:48-51`). |

## What Works Well

- **Verified — fake-live-output loophole closed:** source-stated values are extracted, unknown values remain `None`, and the earlier direct contradiction scenarios now produce the source values and `eligible=False` where applicable (`backend/tests/test_university_tools.py:65-89`; `backend/tests/test_scholarship_tools.py:60-84`). This removes the prior critical-integrity cap.
- **Verified — genuine dynamic agent loop:** `agent_decide_node` selects an action at runtime, `tool_execute_node` records the observation, the graph returns to decision, and final output goes through the verifier (`backend/agents/orchestrator.py:226-330`).
- **Verified — real reflection behavior:** the compiled workflow test requires three LLM turns and proves that a USD 40,000 recommendation against a USD 20,000 budget is rejected and corrected (`backend/tests/test_agent_loop.py:277-336`).
- **Verified — safer structured decisions:** missing/malformed decisions and unsupported tools fail closed; the prompt and executable action name now agree (`backend/agents/orchestrator.py:132-180`; `backend/tests/test_agent_loop.py:173-237`).
- **Verified — profile grounding:** `get_canonical_profile_type` handles explicit and inferred UG/PG profiles, and Class 12 data remains in the undergraduate prompt (`backend/app/core/student_rag.py:14-38`; `backend/tests/test_agent_loop.py:139-169`).
- **Verified — improved MCP-equivalent catalog:** initialized discovery, schema reconciliation, server mapping, remote call dispatch, and local fallback are present (`backend/tools/mcp_client.py:32-142`; `backend/tools/registry.py:56-148`).
- **Verified — reproducible backend checks:** with repository dependencies available locally, `python -m pytest -q -p pytest_asyncio.plugin` produced **44 passed, 1 warning in 5.15s**. `python -m compileall -q agents app mcp_servers mcp_tools prompts services tools tests` passed.

## Critical Gaps and Loopholes

### 1. Missing facts are still presented as positive eligibility

**Finding:** When a source does not state tuition or minimum CGPA, both fields correctly become `None`, but the result is labelled `eligible=True`. The scholarship path behaves the same way when its CGPA requirement is absent.

**Evidence:** University checks explicitly treat unknown tuition and CGPA as passing (`backend/tools/university_tools.py:139-150`); scholarship eligibility treats an unknown requirement as passing (`backend/tools/scholarship_tools.py:123-134`). The tests encode this behavior (`backend/tests/test_university_tools.py:54-62`; `backend/tests/test_scholarship_tools.py:49-57`). An independent probe with no requirement facts returned `min_cgpa=None`, `avg_tuition_usd_per_year=None`, and `eligible=True`.

**Why it matters for L2:** The prior fabrication is gone, but `True` is still a factual conclusion unsupported by the observation. A student may interpret “eligible” as verified rather than “not enough data to decide.”

**Example fix:** Replace the Boolean with a three-state result such as `eligible`, `ineligible`, or `unknown`, plus `eligibility_reasons` and `missing_requirements`. Only return eligible when every required constraint used by the recommendation is sourced and satisfied.

### 2. Reflection does not establish claim-level faithfulness

**Finding:** The verifier checks whether fees exceed the student's budget, not whether the fee stated in the final answer equals the observed fee. Consequently, a fabricated amount can pass if it is below budget and includes a citation.

**Evidence:** Budget validation compares structured university tuition with the profile budget (`backend/agents/verifier.py:273-291`), while message dollar inspection is also budget-oriented rather than observation-oriented. An independent probe used an observation of USD 10,000 and a cited answer claiming USD 15,000; `verifier_node` returned `verifier_passed=True` and “All constraints ... verified successfully.”

**Why it matters for L2:** A correction loop is valuable only if its evaluation criteria catch the relevant hallucination. Current tests prove budget correction, not full grounding.

**Example fix:** Normalize answer claims into `(entity, field, value, unit, source)` tuples and require an exact or tolerance-aware match to an observed claim before passing. Add tests for wrong-but-under-budget tuition, wrong CGPA, wrong award, unsupported deadline, and unsupported admission guarantee.

### 3. The displayed faithfulness score is structurally unable to fail

**Finding:** Every non-empty answer receives a minimum faithfulness score of 0.70, and `PASS` requires only 0.50. The displayed metric can therefore never warn for a non-empty hallucinated answer.

**Evidence:** `faithfulness_score` is clamped with `max(0.70, ...)` and status uses a `>= 0.50` threshold (`backend/app/core/rag_evaluator.py:76-85`). An independent probe with an invented university, unsupported USD 15,000 cost, and guaranteed admission returned `faithfulness=0.7` and `status='PASS'`.

**Why it matters for L2:** This is a misleading evaluation metric, even though it is not the graph routing verifier. A user-facing “grounding” score must be capable of reflecting failure.

**Example fix:** Remove the positive floor, score atomic supported claims, calibrate thresholds on a labelled evaluation set, and use `WARN`/`FAIL` for unsupported claims. Do not show the metric as a percentage until it has meaningful calibration.

### 4. GPA and money extraction need explicit units and provenance

**Finding:** Regex extraction treats any GPA value from 0–10 as directly comparable with the student's 10-point CGPA and recognizes only limited USD patterns. A source GPA of 3.5/4 can be compared directly with 7.0/10 and incorrectly pass. Search snippets are also described as “authoritative source text” without verifying source authority.

**Evidence:** Both GPA parsers return a bare float with no scale (`backend/tools/university_tools.py:39-56`; `backend/tools/scholarship_tools.py:38-55`). Tuition/award parsers return a bare USD float without currency conversion or period metadata (`backend/tools/university_tools.py:18-36`; `backend/tools/scholarship_tools.py:17-35`).

**Why it matters for L2:** Correct extraction is not just finding digits; eligibility requires comparable scale, currency, period, degree/program, and source scope.

**Example fix:** Return typed values such as `{value, scale, currency, period, program, source_url, excerpt, confidence}`. Normalize only with an explicit documented conversion and otherwise mark comparison unknown.

### 5. Remote side-effect tools need an agent permission boundary

**Finding:** MCP discovery now makes remote-only tools executable, including Gmail's `send_email`, but the agent's allowed-action catalog has no side-effect or approval filter. HITL state fields remain unused.

**Evidence:** All discovered names are exposed by `get_tool_schemas` (`backend/tools/registry.py:79-86`), accepted by the decision node (`backend/agents/orchestrator.py:147-156`), and remotely dispatched (`backend/tools/registry.py:123-130`). Gmail discovery is tested with `send_email` (`backend/tests/test_mcp_client.py:11-30`); approval fields exist only in state (`backend/agents/state.py:48-51`).

**Why it matters for L2:** Discoverability and executability should not imply permission. An LLM must not autonomously trigger irreversible external communication merely because the tool server is online.

**Example fix:** Add per-agent tool permissions and side-effect metadata. Require an explicit approval state/token before exposing or executing `send_email`, validate recipient/report ownership, and test both denied and approved paths.

### 6. Reproducibility evidence is still backend-focused

**Finding:** Backend unit/integration tests run successfully, but no frontend build was possible in this review environment and no current end-to-end trace with real LLM/Tavily/MCP services is committed.

**Evidence:** Backend test and compile commands passed. Node/npm were unavailable. `docs/demo/test_run.txt` is useful historical evidence but does not replace a current externally integrated trace.

**Why it matters for L2:** The code proves the agent mechanics with mocks; a deployable claim additionally needs service startup and one sanitized real trace.

**Example fix:** Add CI jobs for backend tests and `npm ci && npm run build`; add a redacted smoke trace showing initialize/list, model action, tool call, observation, verifier result, and finish.

## Rulebook Compliance

- **LLM policy layer:** Met — model-mediated structured policy with fail-closed action validation
- **MCP/tool server:** Met for L2 — standalone server/client boundary and remote dispatch exist; standards/permission hardening remains
- **Tool discovery/listing:** Met — initialization, listing, reconciliation, and mapping are implemented
- **Dynamic tool choice:** Met — runtime-dependent action selection with executable allowlist
- **Tool call and observation loop:** Met — implemented and demonstrated through the compiled graph
- **Reflection/evaluation pass:** Met for minimum L2; partial for factual completeness
- **Final answer grounded in fetched data:** Partial — no manufactured tool facts, but unknown eligibility and claim/value verification remain weak
- **Runnable setup and demo evidence:** Met for backend; frontend/external integration not verified in this environment

## Recommended Fix Plan

### 1. Must fix after this review

1. Replace Boolean eligibility with `eligible/ineligible/unknown`; never equate missing tuition or requirements with eligibility.
2. Compare every material final-answer claim against the exact observation, including entity, value, unit, and citation.
3. Remove the 0.70 faithfulness floor and calibrate evaluation thresholds using labelled grounded and hallucinated answers.
4. Carry GPA scale, currency, time period, program, source URL, and source excerpt through extraction and normalization.
5. Permission-gate side-effect MCP tools such as `send_email` with explicit human approval.

### 2. Should fix for stronger practitioner quality

1. Validate remote MCP arguments against the discovered input schema before dispatch and complete the initialized lifecycle expected by the chosen MCP transport.
2. Add authenticated endpoint tests for report ownership and email approval, including a second-user denial case.
3. Replace broad `except Exception: return []` fallbacks with structured error observations and logging so “no matches” is distinguishable from database failure.
4. Add frontend build/type-check CI and a sanitized external-service smoke trace.
5. Qualify README claims such as “production-grade” and “authoritative” until the associated operational evidence exists.

### 3. Stretch improvements

1. Add a versioned evaluation dataset for tool selection, argument validity, claim grounding, eligibility correctness, correction rate, and refusal of unsupported conclusions.
2. Add hostile search-result prompt-injection tests and source-domain trust policies.
3. Add per-tool timeouts, retries, rate limits, audit records, and cost/latency telemetry.

## Final Mentor Recommendation

The latest revision resolves the previous integrity blocker and now demonstrates the core L2 outcomes with executable evidence: dynamic model-mediated tool choice, tool observations, a bounded loop, MCP-style discovery/dispatch, and a real verifier correction cycle. The mentor should still require Sonam to explain the `unknown` eligibility problem, the false-positive faithfulness metric, and side-effect permission design; those are important reliability issues before this can be treated as production guidance.
