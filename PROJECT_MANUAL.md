# EduPilot AI – Complete & Exhaustive System Architecture & Project Manual

> **Official Technical Reference Guide & System Blueprint**  
> Covers System Architecture, Graph Orchestration, 3-State Eligibility Engine, RAG & Reflection Verifier, Standalone Dual-Profile Engine, Model Context Protocol (MCP) Servers, REST APIs, Database Schema, Document Verification Pipeline, and Operational Procedures.

---

## 📋 Table of Contents

1. [System Architecture & Executive Overview](#1-system-architecture--executive-overview)
2. [Root Directory & System Script Catalog](#2-root-directory--system-script-catalog)
3. [Backend Multi-Agent & RAG Core](#3-backend-multi-agent--rag-core)
4. [LangGraph 0.2 ReAct Orchestrator & Reflection Verifier](#4-langgraph-02-react-orchestrator--reflection-verifier)
5. [3-State Eligibility Engine & Scale-Aware Fact Extraction](#5-3-state-eligibility-engine--scale-aware-fact-extraction)
6. [Human-In-The-Loop (HITL) Agent Permission Gate](#6-human-in-the-loop-hitl-agent-permission-gate)
7. [Model Context Protocol (MCP) Server Architecture](#7-model-context-protocol-mcp-server-architecture)
8. [Document Auto-Verification Engine](#8-document-auto-verification-engine)
9. [Database Schema & SQLAlchemy ORM Models](#9-database-schema--sqlalchemy-orm-models)
10. [REST API Endpoint Directory](#10-rest-api-endpoint-directory)
11. [Frontend Application Architecture & Page Matrix](#11-frontend-application-architecture--page-matrix)
12. [Testing, Verification & Operational Quickstart](#12-testing-verification--operational-quickstart)

---

## 1. System Architecture & Executive Overview

**EduPilot AI** is an enterprise-grade multi-agent study-abroad copilot platform. Designed for both high-school graduates (Undergraduate) and university graduates (Postgraduate), it combines dynamic web research, deterministic constraint verification, database matching, financial breakdown calculations, document verification, and executive PDF report generation into a seamless single-page dashboard.

```
                                  ┌─────────────────────────────────────────────────────────┐
                                  │      React 18 SPA (Vite + TypeScript + Tailwind CSS)     │
                                  │                http://localhost:3000                    │
                                  └────────────────────────────┬────────────────────────────┘
                                                               │ REST APIs (HTTP / JSON)
                                                               ▼
                                  ┌─────────────────────────────────────────────────────────┐
                                  │            FastAPI Async Backend (Python 3.12)          │
                                  │                http://localhost:8000                    │
                                  └───────────────┬────────────────────────┬────────────────┘
                                                  │                        │
                    ┌─────────────────────────────┘                        └─────────────────────────────┐
                    ▼                                                                                    ▼
┌───────────────────────────────────────┐                                            ┌───────────────────────────────────────┐
│     LangGraph Multi-Agent Engine      │                                            │      Model Context Protocol (MCP)     │
│  ├── agent_decide_node (Perception)   │                                            │  ├── Gmail MCP Server (Port 8001)     │
│  ├── tool_execute_node (Execution)    │                                            │  └── Core Tools MCP Server (Port 8003)│
│  └── verifier_node (Reflection Audit) │                                            └───────────────────┬───────────────────┘
└───────────────────┬───────────────────┘                                                                │
                    │                                                                                    ▼
                    ▼                                                                ┌───────────────────────────────────────┐
┌───────────────────────────────────────┐                                            │          PostgreSQL Database          │
│   Gemini 3.5 Flash Lite LLM Engine    │                                            │    Profiles, Universities, Grants,    │
└───────────────────────────────────────┘                                            │        Chat Sessions & Reports        │
                                                                                     └───────────────────────────────────────┘
```

### Key Architectural Pillars
- **Dual Standalone Profile Engine**: Completely isolates **Undergraduate (Class 12th)** and **Postgraduate (Master's & PhD)** profiles in PostgreSQL (`student_profiles` unique constraint on `(user_id, profile_type)`). Switching profiles via top-level tabs preserves saved data without cross-profile contamination or data loss.
- **3-State Deterministic Eligibility Engine**: Evaluates university and scholarship criteria as `"eligible"`, `"ineligible"`, or `"unknown"`. Missing requirements (`None`) are **never** treated as passing `True`; they return `"unknown"` with explicit `missing_requirements` arrays.
- **Scale-Aware Fact Extraction**: CGPA/GPA parsing auto-detects 4.0 vs 10.0 grading scales (e.g. `3.5/4.0` is converted to `8.75/10.0` for normalized comparison against student records).
- **Human-In-The-Loop (HITL) Permission Boundary**: Side-effect MCP tools (`send_email`, `send_report`) require an explicit approval token (`approval_granted: True` or `user_confirmed: True`) before execution.
- **Unpadded Faithfulness Evaluator**: RAG evaluation score ranges from `0.0` to `1.0` without artificial floors, properly categorizing answers into `PASS` (`>=0.70`), `WARN` (`0.40 - 0.69`), and `FAIL` (`<0.40`).

---

## 2. Root Directory & System Script Catalog

| File Name | Location | Primary Purpose | Key Logic & Implementation Details |
| :--- | :--- | :--- | :--- |
| **`start.ps1`** | `./start.ps1` | Environment orchestrator & launcher script | Configures binary environment paths (`Node.js`, `PostgreSQL`), starts FastAPI on port 8000, Gmail MCP on port 8001, Core Tools MCP on port 8003, Vite React dev server on port 3000, and auto-launches default browser to `http://localhost:3000`. |
| **`seed_universities.py`** | `./seed_universities.py` | Database populator | Populates 99+ top UGC/QS-ranked universities across 26 countries with QS ranks, tuition, living costs, minimum CGPA, IELTS, and GRE benchmarks. |
| **`seed_29k_universities_bulk.py`** | `./seed_29k_universities_bulk.py` | Bulk dataset loader | Asynchronously inserts extended datasets into PostgreSQL using batch transactions and SQLAlchemy `AsyncSession`. |
| **`patch_seed.py`** | `./patch_seed.py` | Data merger utility | Parses extended university tuples and safely injects global entries into `seed_universities.py` without syntax disruption. |
| **`vercel.json`** | `./vercel.json` | Deployment routing | Configures single-page app SPA rewrites for edge server deployment. |

---

## 3. Backend Core System Architecture

### 📄 `backend/app/main.py`
Entry point for the FastAPI web framework:
- Configures middleware: `CORSMiddleware` (allowing `http://localhost:3000`, `http://127.0.0.1:3000`).
- Registers API routers under `/api/v1` prefix (`profile`, `universities`, `scholarships`, `agents`, `reports`).
- Exposes root system health check `/health` returning status and timestamp.

### 📄 `backend/app/config.py`
Pydantic `BaseSettings` manager reading environment variables:
- `DATABASE_URL`: `postgresql+asyncpg://edupilot:edupilot_pass@localhost:5432/edupilot_db`
- `GEMINI_API_KEY`: API key for Google Gemini 3.5 Flash Lite LLM integration.
- `TAVILY_API_KEY`: Search key for live web search and authoritative fact verification.
- `GMAIL_SMTP_USER` & `GMAIL_SMTP_PASS`: SMTP credentials for email delivery via Gmail MCP Server.

### 📄 `backend/app/database.py`
Async SQLAlchemy database engine setup:
- Engine: `create_async_engine(settings.DATABASE_URL, echo=False, pool_pre_ping=True)`
- Session Maker: `AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)`
- Dependency: `get_db()` async generator providing transaction sessions to FastAPI endpoints.

---

## 4. LangGraph 0.2 ReAct Orchestrator & Reflection Verifier

The multi-agent graph architecture is defined in [`backend/agents/orchestrator.py`](file:///c:/Users/SonamGiri/Desktop/Temp/EduNavigtor%20ai/backend/agents/orchestrator.py) and [`backend/agents/verifier.py`](file:///c:/Users/SonamGiri/Desktop/Temp/EduNavigtor%20ai/backend/agents/verifier.py).

```
                     ┌───────────────────────────────────┐
                     │     START (Student State Payload) │
                     └─────────────────┬─────────────────┘
                                       │
                                       ▼
                     ┌───────────────────────────────────┐
                     │         agent_decide_node         │ ◄─────────────────────────┐
                     │    (LLM Action & Thought)         │                           │
                     └─────────────────┬─────────────────┘                           │
                                       │                                             │
                      ┌────────────────┴────────────────┐                            │
                      │                                 │                            │
                      ▼                                 ▼                            │
         [Action: Tool Call]                     [Action: Finish]                    │
                      │                                 │                            │
                      ▼                                 ▼                            │
         ┌─────────────────────────┐       ┌─────────────────────────┐               │
         │    tool_execute_node    │       │      verifier_node      │               │
         │ ├── HITL Permission Gate│       │ ├── CGPA & Budget Audit │               │
         │ └── MCP/Local Dispatch  │       │ ├── Observation Matcher │               │
         └────────────┬────────────┘       │ └── RAG Faithfulness    │               │
                      │                    └────────────┬────────────┘               │
                      │                                 │                            │
                      └────────────────────────┐        ├────────────────────────────┘
                                               │        │ (Verifier Critique Feedback Loop)
                                               ▼        ▼
                                          [Passed / Max Turns]
                                               │
                                               ▼
                                   ┌─────────────────────────┐
                                   │           END           │
                                   └─────────────────────────┘
```

### Node Mechanics Breakdown

#### 1. `agent_decide_node`
- Inspects active student profile (`undergraduate` vs `postgraduate`) and runs `retrieve_student_rag_context()`.
- Renders prompt containing RAG student context, execution tool schemas, previous observations, and verifier critique feedback.
- Parses LLM output using `ReActDecisionModel` (Pydantic). If parsing fails or an invalid tool is selected, fails closed to prevent illegal execution.

#### 2. `tool_execute_node`
- Intercepts selected tool call (`search_universities`, `search_scholarships`, `calculate_financial_breakdown`, `send_email`, `send_report`).
- Checks **Human-In-The-Loop (HITL) Agent Permission Gate**: If tool is in `SIDE_EFFECT_TOOLS` (`send_email`, `send_report`) and `approval_granted != True`, execution is blocked and returns `requires_approval=True`.
- Dispatches tool execution to local database handlers or remote Model Context Protocol (MCP) tool servers over JSON-RPC 2.0.

#### 3. `verifier_node`
- Audits final answer against raw tool observations and profile constraints.
- **CGPA Verification**: Ensures recommended universities do not exceed student's CGPA.
- **Budget Compliance**: Ensures tuition fees do not exceed student's annual budget.
- **Factual Grounding Check**: Scans candidate response text for dollar amount claims. If response claims tuition (e.g. `$15,000`) that contradicts tool observations (e.g. `$10,000`), flags `Factual Grounding Violation` and forces graph retry loop.
- **Unpadded RAG Faithfulness Score**: Calculates text and numeric claim grounding (`0.0` to `1.0`) without score padding or floors.

---

## 5. 3-State Eligibility Engine & Scale-Aware Fact Extraction

Implemented in [`backend/tools/university_tools.py`](file:///c:/Users/SonamGiri/Desktop/Temp/EduNavigtor%20ai/backend/tools/university_tools.py) and [`backend/tools/scholarship_tools.py`](file:///c:/Users/SonamGiri/Desktop/Temp/EduNavigtor%20ai/backend/tools/scholarship_tools.py).

### 3-State Logic Matrix

```python
def compute_university_eligibility(user_max_tuition, user_min_cgpa, est_tuition, est_min_cgpa):
    missing_requirements = []
    if user_max_tuition is not None and est_tuition is None:
        missing_requirements.append("avg_tuition_usd_per_year")
    if user_min_cgpa is not None and est_min_cgpa is None:
        missing_requirements.append("min_cgpa")

    # Strict: Missing facts return 'unknown' and eligible=False
    if missing_requirements:
        return {
            "eligibility_status": "unknown",
            "eligible": False,
            "missing_requirements": missing_requirements,
            "reason": f"Insufficient source data to verify: {', '.join(missing_requirements)}"
        }

    is_budget_ok = (user_max_tuition is None) or (est_tuition <= user_max_tuition)
    is_cgpa_ok = (user_min_cgpa is None) or (user_min_cgpa >= est_min_cgpa)

    if is_budget_ok and is_cgpa_ok:
        return {"eligibility_status": "eligible", "eligible": True, "missing_requirements": [], "reason": "All constraints satisfied."}
    else:
        return {"eligibility_status": "ineligible", "eligible": False, "missing_requirements": [], "reason": "Constraints violated."}
```

### Scale-Aware CGPA/GPA Extraction
`extract_min_cgpa_from_text` inspects source text for explicit grading scale markers:
- Detects patterns like `"3.5/4.0 GPA"` or `"3.5 out of 4"`.
- Converts 4.0 scale GPAs to 10.0 scale: `normalized_cgpa = (gpa_4_scale / 4.0) * 10.0`.
- Ensures accurate comparison against student CGPA without scale conflation.

---

## 6. Human-In-The-Loop (HITL) Agent Permission Gate

To prevent autonomous AI execution of irreversible real-world actions (e.g. sending emails to university admissions or external contacts), side-effect tools are permission-gated in `tool_execute_node`:

```python
SIDE_EFFECT_TOOLS = {"send_email", "send_report"}

if tool_name in SIDE_EFFECT_TOOLS:
    hitl_approved = (
        state.get("approval_granted") is True
        or state.get("hitl_approved") is True
        or tool_args.get("user_confirmed") is True
    )
    if not hitl_approved:
        return {
            **state,
            "observations": [{
                "tool": tool_name,
                "status": "blocked",
                "observation": f"Permission Denied: '{tool_name}' requires explicit HITL approval.",
                "requires_approval": True,
            }],
            "requires_approval": True,
            "approval_action": tool_name,
        }
```

---

## 7. Model Context Protocol (MCP) Server Architecture

EduPilot AI incorporates the Model Context Protocol (MCP) standard to separate specialized tools into decoupled services:

### 1. Gmail MCP Server (`backend/mcp_servers/gmail_mcp_server.py`)
- **Port**: `8001`
- **JSON-RPC Tools**: `send_email`, `draft_email`, `send_report`
- **Execution Mechanism**: Connects via SSL (`smtp.gmail.com:465`). If credentials are omitted, safely dumps generated HTML emails to `backend/reports/sent_emails/` for inspection without failing.

### 2. Core Tools MCP Server (`backend/mcp_servers/core_tools_mcp_server.py`)
- **Port**: `8003`
- **JSON-RPC Tools**: `search_universities`, `search_scholarships`, `calculate_financial_breakdown`, `extract_transcript_data`.
- **Schema Reconciliation**: Automatically reconciles local input parameters with MCP JSON schemas.

---

## 8. Document Auto-Verification Engine

Located in [`backend/tools/document_tools.py`](file:///c:/Users/SonamGiri/Desktop/Temp/EduNavigtor%20ai/backend/tools/document_tools.py):

- **Text Extraction**: Uses `PyPDF2` / `pdfplumber` with regular expression structural parsing.
- **Verification Rule Engine**:
  - `class_12_marksheet`: Extracts Class 12th percentage and stream, auto-populating student profile.
  - `sat_scorecard` / `act_scorecard`: Extracts SAT/ACT math & reading scores.
  - `ielts` / `toefl` / `pte`: Extracts overall band score and individual test components.
  - `resume`: Extracts total years of professional work experience.

---

## 9. Database Schema & SQLAlchemy ORM Models

### `users` Table
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY` | User unique identifier |
| `email` | `VARCHAR(255)` | `UNIQUE, NOT NULL` | Login email address |
| `hashed_password` | `VARCHAR(255)` | `NOT NULL` | Security hash |
| `full_name` | `VARCHAR(255)` | `NULLABLE` | Student display name |

### `student_profiles` Table
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY` | Profile record ID |
| `user_id` | `UUID` | `FOREIGN KEY(users.id)` | Owner user ID |
| `profile_type` | `VARCHAR(50)` | `NOT NULL` | `"undergraduate"` or `"postgraduate"` |
| `class_12_percentage` | `FLOAT` | `NULLABLE` | Class 12 Board score (UG mode) |
| `class_12_stream` | `VARCHAR(100)` | `NULLABLE` | Academic stream (PCM, PCB, Commerce, Arts) |
| `cgpa` | `FLOAT` | `NULLABLE` | Bachelor CGPA score (PG mode) |
| `cgpa_scale` | `FLOAT` | `DEFAULT 10.0` | CGPA grading scale (10.0 or 4.0) |
| `degree` | `VARCHAR(100)` | `NULLABLE` | Current/Completed Bachelor degree name |
| `ielts_score` | `FLOAT` | `NULLABLE` | Overall IELTS band |
| `gre_score` | `INTEGER` | `NULLABLE` | Overall GRE score |
| `preferred_countries` | `JSONB` | `DEFAULT []` | Array of target destination country strings |
| `total_budget_usd` | `FLOAT` | `NULLABLE` | Maximum annual tuition & living budget |
| `documents` | `JSONB` | `DEFAULT {}` | Dictionary of uploaded document metadata & paths |
| **UNIQUE** | `(user_id, profile_type)` | `CONSTRAINT` | Enables dual independent profile storage |

### `universities` Table
| Column | Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | `UUID` | `PRIMARY KEY` | University ID |
| `name` | `VARCHAR(300)` | `NOT NULL` | Institution name |
| `country_id` | `UUID` | `FOREIGN KEY` | Country relation |
| `qs_world_rank` | `INTEGER` | `NULLABLE` | QS World Ranking |
| `avg_tuition_usd_per_year`| `FLOAT` | `NULLABLE` | Annual tuition fee in USD |
| `avg_living_cost_usd_per_year`| `FLOAT` | `NULLABLE` | Annual living cost in USD |
| `min_cgpa` | `FLOAT` | `NULLABLE` | Minimum CGPA benchmark |

---

## 10. REST API Endpoint Directory

### Profile API (`/api/v1/profile`)
- `GET /api/v1/profile?profile_type=undergraduate`: Fetch active Undergraduate profile (auto-creates default if missing).
- `GET /api/v1/profile?profile_type=postgraduate`: Fetch active Postgraduate profile (auto-creates default if missing).
- `POST /api/v1/profile`: Create/Update profile for specified `profile_type`.
- `POST /api/v1/profile/upload-document`: Upload and auto-verify transcript/IELTS document.
- `DELETE /api/v1/profile?profile_type=...`: Delete specified profile record.

### AI Agents & Copilot API (`/api/v1/agents`)
- `POST /api/v1/agents/run`: Trigger full LangGraph agent graph run and auto-generate PDF report.
- `POST /api/v1/agents/chat`: Conversational agent copilot chat endpoint auto-grounding on student's active profile.
- `GET /api/v1/agents/sessions`: List user's active chat sessions.
- `GET /api/v1/agents/sessions/{session_id}`: Retrieve session history.

### Universities & Grants API (`/api/v1/universities`, `/api/v1/scholarships`)
- `GET /api/v1/universities`: Search and filter universities by country, budget, CGPA, and course.
- `GET /api/v1/scholarships`: Search eligible scholarships with eligibility gap analysis.

---

## 11. Frontend Application Architecture & Page Matrix

Built with **React 18 + TypeScript + Vite + Tailwind CSS**:

### Key Application Pages (`frontend/src/pages/`)
1. **`ProfilePage.tsx`**:
   - Features top profile switcher tabs (**🎓 Graduation Profile** vs **🔬 Postgraduate Profile**).
   - Renders 6-Pillar AI Candidate Evaluation Matrix.
   - Drag-and-drop document upload with auto-verification feedback.
   - Non-negative value clamping on input fields.
2. **`ChatPage.tsx`**:
   - Interactive AI Copilot chat interface.
   - Displays live grounding badge (`🔬 Grounded in Master's Profile` vs `🎓 Grounded in Class 12th Profile`).
   - Markdown table rendering, status badges, and expandable agent execution trajectory log.
3. **`UniversitiesPage.tsx` & `UniversityDetailPage.tsx`**:
   - Multi-country university finder with Tier categorization (Reach, Target, Safety).
4. **`BudgetPage.tsx`**:
   - Live tuition & living expense breakdown calculator supporting USD ($) ↔ INR (₹) conversion.
5. **`ScholarshipsPage.tsx`**:
   - Match finder showing 3-state eligibility badges (`Eligible`, `Ineligible`, `Unknown Requirement`).
6. **`TimelinePage.tsx`**:
   - Application roadmap with custom user-defined intakes, custom task creation modal, and local persistence.
7. **`ReportsPage.tsx`**:
   - Executive PDF report viewer with direct email dispatch trigger.

---

## 12. Testing, Verification & Operational Quickstart

### Environment Startup Command
To launch the full stack (FastAPI Backend, Gmail MCP, Core Tools MCP, React Frontend):
```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

### Automated Verification Commands

#### 1. Backend Pytest Execution
Runs all 46 backend unit, integration, benchmark, and graph execution tests:
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest
```

#### 2. Frontend TypeScript Build Verification
Ensures 0 compilation or type errors across React components:
```powershell
cd frontend
npx tsc --noEmit
```

---

*EduPilot AI – System Architecture Manual & Technical Reference Guide*
