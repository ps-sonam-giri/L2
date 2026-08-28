# EduPilot AI – Multi-Agent Study Abroad Copilot

**EduPilot AI** is an end-to-end, production-grade **Multi-Agent AI Platform & Copilot** engineered to guide Indian students through every step of their study abroad journey.

Powered by **LangGraph stateful agent orchestration**, **custom Model Context Protocol (MCP) servers**, **PostgreSQL**, **FastAPI**, **React 18**, and **AI Document Extraction Engine**, EduPilot AI transforms study abroad planning from overwhelming research into an automated, transparent, and personalized experience.

---

## 🏗️ Complete System Architecture

```
                                ┌────────────────────────────────────────────────┐
                                │    React 18 SPA (TypeScript + Tailwind CSS)    │
                                │              http://localhost:3000             │
                                └───────────────────────┬────────────────────────┘
                                                        │ REST API / JSON
                                                        ▼
                                ┌────────────────────────────────────────────────┐
                                │         FastAPI Async Backend (Python 3.12)    │
                                │              http://localhost:8000             │
                                └───────────────┬────────────────┬───────────────┘
                                                │                │
                       ┌────────────────────────┘                └────────────────────────┐
                       ▼                                                                  ▼
 ┌───────────────────────────────────────────┐                                      ┌───────────────────────────┐
 │   LangGraph ReAct Agent Orchestrator      │                                      │    MCP Servers & Tools    │
 │                                           │                                      │                           │
 │  ├── 1. ReAct Decision Node               │                                      │ ├── Gmail MCP (Port 8001) │
 │  ├── 2. Tool Execution Node               │                                      │ ├── Core Tools (Port 8003)│
 │  └── 3. Reflection & Verifier Node        │                                      │ └── Filesystem PDF MCP    │
 └─────────────┬─────────────────────────────┘                                      └─────────────┬─────────────┘
               │                                                                                  │
               ▼                                                                                  ▼
 ┌───────────────────────────┐                                                      ┌───────────────────────────┐
 │  LLM Engine (Gemini 1.5   │                                                      │    PostgreSQL Database    │
 │  Flash / Groq / Qwen2.5)  │                                                      │   Profiles, Universities, │
 └───────────────────────────┘                                                      │    Scholarships, Reports  │
                                                                                    └───────────────────────────┘
```

---

## 🤖 Dynamic ReAct Orchestrator & LangGraph Architecture

```
                                    User Request / Student Profile Input
                                                │
                                                ▼
                                   ┌───────────────────────────┐
                                   │    ReAct Decision Node    │ ◄──────────────────┐
                                   │  (Perceive -> Reason)     │                    │
                                   └─────────────┬─────────────┘                    │
                                                 │                                  │
                                                 ▼                                  │
                                   ┌───────────────────────────┐                    │
                                   │    Tool Execution Node    │                    │
                                   │  (MCP JSON-RPC Dispatch)  │                    │
                                   └─────────────┬─────────────┘                    │
                                                 │                                  │
                                                 ▼                                  │
                                   ┌───────────────────────────┐                    │
                                   │   Reflection & Verifier   │                    │
                                   │ (CGPA / Budget Auditing)  │                    │
                                   └─────────────┬─────────────┘                    │
                                                 │                                  │
                                       ┌─────────┴─────────┐                        │
                                       │                   │                        │
                                       ▼                   ▼                        │
                                 [Passed Audit]     [Critique / Retry] ─────────────┘
                                       │
                                       ▼
                                   Final Answer & PDF Report
```

### Core System Components:
1. **ReAct Orchestrator Node (`backend/agents/orchestrator.py`)**: Bounded central decision loop that perceives student profile data (CGPA, backlogs, budget, degree), reasons over accumulated observations, and decides next tool actions.
2. **Model Context Protocol (MCP) Tool Suite (`backend/tools/`)**: Typed, schema-validated tool ecosystem exposing `search_universities`, `search_scholarships`, `calculate_financial_breakdown`, `extract_transcript_data`, and `tavily_search` via official `mcp` Python SDK and SSE transport.
3. **Reflection & Verification Node (`backend/agents/verifier.py`)**: Automated audit engine enforcing hard CGPA constraints, tuition budget caps, factual grounding, and web claim citations before final output release.
4. **Report & Email Dispatcher (`backend/services/report_service.py` & `backend/mcp_tools/gmail_mcp.py`)**: Renders executive summary PDFs via ReportLab and delivers email reports over Gmail MCP server.

---

## 🌐 Compare Universities Worldwide Engine

The platform features an advanced **Global University Comparison Engine**:
- **Dynamic Live Web Search Fallback**: Query any university in the world (e.g. Harvard, Oxford, TUM Munich, ETH Zurich, NUS Singapore, IIT Bombay). If not pre-seeded in database, the backend queries live web data to extract QS rank, tuition, acceptance rate, CGPA, IELTS score, and scholarships.
- **Region & Country Filters**: Filter by 14+ world destinations (USA 🇺🇸, UK 🇬🇧, Canada 🇨🇦, Germany 🇩🇪, Australia 🇦🇺, Singapore 🇸🇬, Japan 🇯🇵, India 🇮🇳, Switzerland 🇨🇭, etc.).
- **Side-by-Side Table**: Compare up to 4 universities simultaneously with automatic "Best Choice" highlight badges.

---

## 📑 AI Document Extraction Engine

Located in `backend/tools/document_tools.py`, the engine processes uploaded PDFs (transcripts, test scorecards, resumes):
- **Transcripts**: Auto-detects and extracts CGPA/GPA.
- **IELTS Scorecards**: Auto-detects Listening, Reading, Writing, Speaking bands and TRF number.
- **Resumes/CV**: Structural check of Education, Work Experience, Projects, and Skills.

---

## ⚡ Model Context Protocol (MCP) Integration

EduPilot AI leverages two standalone MCP Servers built using the official `mcp` Python SDK (`mcp.server.Server`) over SSE transport:
1. **Gmail MCP Server (`http://localhost:8001/sse`)**: Handles direct email dispatch of PDF reports to user inboxes using SMTP with a local fallback queue (`backend/reports/sent_emails/`).
2. **Core Tools MCP Server (`http://localhost:8003/sse`)**: Exposes university search, scholarship lookup, document extraction, and financial calculation tools over official MCP SDK SSE transport.

---

## 🛠️ Tech Stack

| Layer | Technology | Details |
| :--- | :--- | :--- |
| **Frontend** | React 18, Vite, TypeScript | Type-safe Single Page Application |
| **Styling & UI** | Tailwind CSS, Framer Motion, Lucide Icons | Animated, responsive interface |
| **State Management** | React Query, Zustand | Async state and query caching |
| **Backend API** | FastAPI (Python 3.12) | High-performance async REST framework |
| **Agent Framework** | LangGraph 0.2 | Stateful multi-agent graph DAG |
| **LLM Provider** | Gemini 1.5 Flash / Groq / Qwen2.5 | Multi-model LLM engine |
| **Database** | PostgreSQL 18 | Relational database for unis & profiles |
| **Protocol** | Model Context Protocol (MCP) | Modular microservice tool servers |
| **PDF Generation** | ReportLab | Executive PDF generation |

---

## 🌐 Service Ports & Endpoints

| Service | Port | Endpoint URL | Description |
| :--- | :--- | :--- | :--- |
| **Frontend Web App** | `3000` | [http://localhost:3000](http://localhost:3000) | React Frontend Application |
| **Backend API** | `8000` | [http://localhost:8000](http://localhost:8000) | FastAPI Core Backend |
| **API Docs (Swagger)** | `8000` | [http://localhost:8000/docs](http://localhost:8000/docs) | Interactive OpenAPI Documentation |
| **Gmail MCP Server** | `8001` | [http://localhost:8001](http://localhost:8001) | MCP Server for Email & Report Dispatch |
| **Core Tools MCP Server**| `8003` | [http://localhost:8003](http://localhost:8003) | MCP Server for University/Scholarship Tools |

---

## 🚀 Quick Start Instructions

### 1. Environment Setup (Clean Machine)

#### Backend Setup
```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

#### Frontend Setup
```powershell
cd frontend
npm install
```

### 2. One-Click Automated Start
Launch all services with a single PowerShell script:
```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

### 3. Manual Startup

#### Step 1: Verify PostgreSQL
Ensure PostgreSQL is running locally on port 5432 with database `edupilot_db`.

#### Step 2: Seed Database
```powershell
cd backend
.\venv\Scripts\python.exe ..\seed_universities.py
```

#### Step 3: Run Backend API
```powershell
cd backend
.\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```

#### Step 4: Run MCP Servers
```powershell
# Gmail MCP (Port 8001)
.\venv\Scripts\python.exe -m mcp_servers.gmail_mcp_server

# Core Tools MCP (Port 8003)
.\venv\Scripts\python.exe -m mcp_servers.core_tools_mcp_server
```

#### Step 5: Run Frontend
```powershell
cd frontend
npm run dev
```

#### Step 6: Run Pytest Test Suite
```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```

---

## 📦 Packaging & Resubmission Instructions

Before zip submission or sharing:
1. **Clean Runtime Test Artifacts**:
   ```powershell
   Remove-Item -Path "backend/reports/generated/*.pdf" -Force -ErrorAction SilentlyContinue
   Remove-Item -Path "backend/reports/generated/sent_emails/*" -Force -Recurse -ErrorAction SilentlyContinue
   ```
2. **Pre-Zip Security Check**:
   - Ensure `backend/.env` (which contains live API keys and SMTP credentials) is **NEVER** included in submitted zip files. `.gitignore` explicitly excludes `.env` and `backend/.env`.
   - Distribute only `.env.example` with placeholder credentials.

---

## 📜 License

EduPilot AI is open-source software licensed under the **MIT License**.


