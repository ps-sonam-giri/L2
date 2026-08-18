# EduPilot AI – Complete & Exhaustive Project Manual

> **System Blueprint & Technical Reference Guide**  
> Covers system architecture, file structure, configuration, line-by-line backend workflows, multi-agent state graph orchestration, MCP protocol servers, database models, document verification engine, and frontend components.

---

## 📋 Table of Contents

1. [Executive Summary & Architecture](#1-executive-summary--architecture)
2. [Root Workspace Files](#2-root-workspace-files)
3. [Backend Core System Architecture](#3-backend-core-system-architecture)
4. [LangGraph 7-Agent Orchestrator](#4-langgraph-7-agent-orchestrator)
5. [Document Processing & Verification Engine](#5-document-processing--verification-engine)
6. [Model Context Protocol (MCP) Servers](#6-model-context-protocol-mcp-servers)
7. [Database Schema & Models](#7-database-schema--models)
8. [REST API Endpoints & Routes](#8-rest-api-endpoints--routes)
9. [Frontend Application Architecture](#9-frontend-application-architecture)
10. [Operations, Quick Start & Troubleshooting](#10-operations-quick-start--troubleshooting)

---

## 1. Executive Summary & Architecture

**EduPilot AI** is a multi-agent AI platform built to assist students throughout their international education journey. Unlike static portals, it combines:
- **LangGraph 0.2** stateful multi-agent graph execution
- **FastAPI** asynchronous backend framework
- **PostgreSQL** relational database with 99+ pre-seeded top universities across 26 countries
- **Custom MCP (Model Context Protocol) Servers** for email dispatch and core domain tools
- **PyPDF / OCR Document Verification Engine** for auto-parsing Marksheets, IELTS scorecards, CVs, and SOPs
- **React 18 + TypeScript + Vite + Tailwind CSS** interactive dashboard

### High-Level System Flow

```
                      ┌────────────────────────────────────────────────┐
                      │    React 18 SPA (TypeScript + Tailwind CSS)    │
                      │               http://localhost:3000            │
                      └───────────────────────┬────────────────────────┘
                                              │ REST API / HTTP
                                              ▼
                      ┌────────────────────────────────────────────────┐
                      │          FastAPI Async Backend (Python)        │
                      │               http://localhost:8000            │
                      └───────────────┬────────────────┬───────────────┘
                                      │                │
             ┌────────────────────────┘                └────────────────────────┐
             ▼                                                                  ▼
┌───────────────────────────┐                                      ┌───────────────────────────┐
│   LangGraph Multi-Agent   │                                      │    MCP Servers & Tools    │
│       Orchestrator        │                                      │ ├── Gmail MCP (Port 8001) │
│  ├── Profile Agent        │                                      │ └── Core Tools (Port 8003)│
│  ├── Country Rec Agent    │                                      └─────────────┬─────────────┘
│  ├── University Agent     │                                                    │
│  ├── Scholarship Agent    │                                                    │
│  ├── Finance Agent        │                                                    │
│  ├── Timeline Agent       │                                                    ▼
│  └── Report Agent         │                                      ┌───────────────────────────┐
└────────────┬──────────────┘                                      │    PostgreSQL Database    │
             │                                                     │   Profiles, Universities, │
             ▼                                                     │    Scholarships, Reports  │
┌───────────────────────────┐                                      └───────────────────────────┘
│  LLM Engine (Gemini /     │
│      Ollama Qwen2.5)      │
└───────────────────────────┘
```

---

## 2. Root Workspace Files

### 📄 `start.ps1`
- **Location**: `start.ps1`
- **Purpose**: PowerShell startup orchestrator script that launches the entire stack (FastAPI, Gmail MCP Server, Core Tools MCP Server, React Frontend) without Docker.
- **Detailed Line-by-Line Breakdown**:
  - `Line 4`: `$env:PATH += ";C:\Program Files\nodejs;C:\Program Files\PostgreSQL\18\bin"` — Appends Node.js and PostgreSQL binaries to PATH.
  - `Lines 6-8`: Sets `$ROOT`, `$BACKEND`, and `$FRONTEND` absolute directory paths.
  - `Lines 18-19`: Spawns a background PowerShell process for FastAPI backend (`uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`).
  - `Lines 25-26`: Spawns a background PowerShell process for Gmail MCP Server (`python -m mcp_servers.gmail_mcp_server` on port 8001).
  - `Lines 32-33`: Spawns Core Tools MCP Server (`python -m mcp_servers.core_tools_mcp_server` on port 8003).
  - `Lines 39-40`: Spawns React Frontend via Vite (`npm run dev` on port 3000).
  - `Lines 55-56`: Sleeps 5 seconds and automatically opens `http://localhost:3000` in the system default web browser.

### 📄 `patch_seed.py`
- **Location**: `patch_seed.py`
- **Purpose**: Patch script that extracts extended global university entries from `temp_seed.py` and injects them into `seed_universities.py`.
- **Detailed Line-by-Line Breakdown**:
  - `Lines 4-8`: Reads file lines from `seed_universities.py` and `temp_seed.py`.
  - `Line 11`: Slices `temp_lines[163:300]` containing missing global university tuple definitions.
  - `Lines 14-18`: Finds index of `GLOBAL_UNIVERSITIES = [` insertion point.
  - `Lines 25`: Merges slices into `new_seed_lines`.
  - `Lines 28-55`: Replaces `all_groups` definition array to include `(GLOBAL_UNIVERSITIES, None)`.
  - `Lines 57-58`: Writes updated content back to `seed_universities.py`.

### 📄 `seed_universities.py`
- **Location**: `seed_universities.py`
- **Purpose**: PostgreSQL seeder script populating 99 top universities across 26 countries.
- **Detailed Line-by-Line Breakdown**:
  - `Lines 4-7`: Connects to local PostgreSQL database (`edupilot_db`) using `psycopg2`.
  - `Lines 11-40`: Defines `new_countries` tuples with cost of living, average IELTS, tuition, post-study work years, pros/cons, and top fields.
  - `Lines 45-55`: Defines university tuple lists (`UNIVERSITIES`, `UK_UNIVERSITIES`, `CANADA_UNIVERSITIES`, `AUS_UNIVERSITIES`, `GER_UNIVERSITIES`, `OTHER_UNIVERSITIES`, `GLOBAL_UNIVERSITIES`).
  - Iterates over each university, calculates target GRE/IELTS/GPA requirements, and executes `INSERT INTO universities (...) ON CONFLICT DO NOTHING`.

### 📄 `vercel.json`
- **Location**: `vercel.json`
- **Purpose**: Single-page application (SPA) rewrite rules for Vercel edge deployment routing all incoming paths to `/index.html`.

---

## 3. Backend Core System Architecture

### 📄 `backend/app/main.py`
- **Purpose**: Entry point for the FastAPI application.
- **Key Mechanics**:
  - Initializes `FastAPI(title="EduPilot AI API", version="1.0.0")`.
  - Configures `CORSMiddleware` allowing `http://localhost:3000`, `http://127.0.0.1:3000`, and production domains.
  - Registers API v1 routes via `app.include_router(api_router, prefix="/api/v1")`.
  - Exposes health check endpoint `GET /` and `GET /health`.

### 📄 `backend/app/config.py`
- **Purpose**: Environment configuration managed by Pydantic `BaseSettings`.
- **Key Parameters**:
  - `DATABASE_URL`: PostgreSQL connection URI (`postgresql://edupilot:edupilot_pass@localhost:5432/edupilot_db`).
  - `GEMINI_API_KEY` / `OPENAI_API_KEY` / `TAVILY_API_KEY`: External AI service keys.
  - `DEFAULT_LLM_PROVIDER`: Switcher between `"gemini"`, `"qwen"`, and `"openai"`.
  - `GMAIL_SMTP_USER` & `GMAIL_SMTP_PASS`: Credentials for Gmail MCP server email delivery.

### 📄 `backend/app/database.py`
- **Purpose**: SQLAlchemy connection setup.
- **Key Mechanics**:
  - Creates SQLAlchemy engine with connection pooling.
  - Instantiates `SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)`.
  - Provides `get_db()` dependency generator for route handlers.

---

## 4. LangGraph 7-Agent Orchestrator

The intelligence engine uses **LangGraph 0.2** state graph execution in `backend/agents/orchestrator.py`.

```
                    ┌────────────────────────┐
                    │   START (User Profile) │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │     Profile Agent      │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │ Country Rec Agent      │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │    University Agent    │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │   Scholarship Agent    │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │     Finance Agent      │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │     Timeline Agent     │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │      Report Agent      │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │   END (Final Report)   │
                    └────────────────────────┘
```

### Agent Detailed Breakdown:

1. **`profile_agent.py`**
   - Validates CGPA scale (converts 10-point Indian scale to 4.0 GPA equivalence).
   - Flags missing test scores (IELTS, TOEFL, GRE, GMAT) and sets baseline profile metrics.

2. **`country_rec_agent.py`**
   - Scores destination countries based on user budget, target major, and desired post-study work visa duration (PSW).
   - Generates weighted suitability ranking scores (0-100%).

3. **`university_agent.py`**
   - Queries database and classifies matched universities into 3 tiers:
     - 🟢 **Target / Safe**: High acceptance likelihood.
     - 🟡 **Moderate Match**: Balanced academic and financial fit.
     - 🔴 **Reach**: Ivy League / High competition tier.

4. **`scholarship_agent.py`**
   - Matches government, merit, and departmental grants.
   - Evaluates gap criteria (e.g. *"Needs CGPA >= 8.5, currently 7.8"*).

5. **`finance_agent.py`**
   - Computes total cost of attendance (Tuition + Living + Health Insurance + Visa + Flight - Matched Grants).
   - Formats side-by-side financial breakdown in **USD ($)** and **INR (₹)** using live exchange rate parameters.

6. **`timeline_agent.py`**
   - Constructs a month-by-month milestone roadmap leading up to intake (e.g., Fall 2026).
   - Dynamically adjusts steps based on existing achievements (e.g. skips IELTS prep if score already exists).

7. **`report_agent.py`**
   - Aggregates state outputs into structured JSON and generates a downloadable PDF using ReportLab styling.

8. **`verifier.py`**
   - Runs audit checks across agent recommendations to prevent hallucinations, mismatched currency logic, or invalid university entry links.

---

## 5. Document Processing & Verification Engine

Located in `backend/tools/document_tools.py`:

```
Uploaded Document ──► Text Extraction (PyPDF / OCR) ──► Structural Rule Matcher ──► Profile Auto-Update
```

| Document Type | Extracted Markers | Auto-Populated Profile Fields |
| :--- | :--- | :--- |
| **Marksheet / Transcript** | Semester, Subject, Credits, Grade, University Name, Cumulative Mark | **CGPA / GPA** score |
| **IELTS Scorecard** | Listening, Reading, Writing, Speaking scores, TRF Number | **Overall IELTS Band** |
| **Resume / CV** | Education history, work experience duration, key skill tags | **Work Experience (Years)** & **Skill Tags** |
| **Statement of Purpose (SOP)** | Keyword density, section structure, word count check | **SOP Readiness Score** & Feedback |

---

## 6. Model Context Protocol (MCP) Servers

EduPilot AI uses the **Model Context Protocol (MCP)** standard to separate tools into dedicated servers:

### ✉️ 1. Gmail MCP Server (`backend/mcp_servers/gmail_mcp_server.py`)
- **Port**: `8001`
- **Exposed Tools**: `send_email`, `draft_email`, `send_report`.
- **Delivery Mechanics**:
  - Attempts live dispatch via SMTP (`smtp.gmail.com:465`) using `GMAIL_SMTP_USER` and `GMAIL_SMTP_PASS`.
  - **Local Dev Fallback**: If SMTP fails or credentials are missing, email payloads are cleanly rendered to HTML files in `backend/reports/sent_emails/` for inspection without breaking execution.

### 🛠️ 2. Core Tools MCP Server (`backend/mcp_servers/core_tools_mcp_server.py`)
- **Port**: `8003`
- **Exposed Tools**: University lookup, scholarship search, finance calculations, and document parsing endpoints exposed over standard JSON-RPC HTTP protocol.

---

## 7. Database Schema & Models

Defined across `backend/app/models/`:

### Models Overview
- **`User`**: Authentication record (email, hashed password, created_at).
- **`Profile`**: Student preferences (degree, major, budget, CGPA, IELTS, GRE, target countries).
- **`University`**: University record (name, country, rank, tuition fee, living cost, min_cgpa, min_ielts, min_gre, acceptance_rate).
- **`Scholarship`**: Grant criteria (name, amount, deadline, eligible_countries, min_cgpa).
- **`Report`**: Evaluation report record (user_id, summary_json, pdf_filepath, generated_at).

---

## 8. REST API Endpoints & Routes

Registered in `backend/app/api/v1/`:

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/auth/register` | Register new student account |
| `POST` | `/api/v1/auth/login` | Authenticate & issue JWT token |
| `GET` | `/api/v1/profile` | Retrieve student profile |
| `POST` | `/api/v1/profile` | Create / Update profile data |
| `POST` | `/api/v1/profile/upload-document` | Upload document for AI auto-extraction |
| `POST` | `/api/v1/agents/run` | Trigger 7-agent LangGraph workflow |
| `POST` | `/api/v1/agents/chat` | Interactive multi-agent conversational session |
| `GET` | `/api/v1/universities` | Search and filter university database |
| `GET` | `/api/v1/reports` | Fetch generated evaluation reports |
| `GET` | `/api/v1/reports/{id}/download` | Download ReportLab generated PDF report |
| `POST` | `/api/v1/reports/email/send` | Send PDF report via Gmail MCP server |

---

## 9. Frontend Application Architecture

Built with **React 18 + TypeScript + Vite + Tailwind CSS** under `frontend/src/`:

### Key Pages:
- 📌 **`ProfilePage.tsx`**: Dynamic multi-step profile builder with drag-and-drop document uploader & auto-fill integration.
- 📌 **`DashboardPage.tsx`**: Central command center for running AI agents and viewing active metrics.
- 📌 **`UniversitiesPage.tsx` & `UniversityDetailPage.tsx`**: University search engine with Tier filters (Target/Moderate/Reach).
- 📌 **`BudgetPage.tsx`**: Financial calculator supporting live USD ($) ↔ INR (₹) toggle.
- 📌 **`ScholarshipsPage.tsx`**: Match finder with eligibility gap badges.
- 📌 **`TimelinePage.tsx`**: Application milestone roadmap view.
- 📌 **`ReportsPage.tsx`**: In-browser PDF previewer and direct email dispatcher.

---

## 10. Operations, Quick Start & Troubleshooting

### Startup Command
Run the master PowerShell script:
```powershell
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

### Manual Individual Commands:
- **FastAPI Backend**: `cd backend && .\venv\Scripts\uvicorn app.main:app --port 8000 --reload`
- **Gmail MCP Server**: `cd backend && .\venv\Scripts\python -m mcp_servers.gmail_mcp_server`
- **Core Tools MCP Server**: `cd backend && .\venv\Scripts\python -m mcp_servers.core_tools_mcp_server`
- **Frontend App**: `cd frontend && npm run dev`

---

*EduPilot AI - Technical Manual & System Guide*
