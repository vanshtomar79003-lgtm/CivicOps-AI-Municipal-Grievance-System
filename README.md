# Project 19: AI-Based Municipal Civic Grievance Operations System

> **"Report a Problem. Let AI Understand It. Get It to the Right Department. Track It Until Resolution."**

> **Disclaimer:** This is an **unofficial educational/demonstration prototype**. It is **NOT** affiliated with, endorsed by, or approved by any government authority or municipal corporation. All preloaded complaints, officers, departments, and contact numbers are clearly labeled **demo data**.

---

## Key Features & Architecture

- **Frontend:** React.js (Vite), Tailwind CSS, Recharts, Lucide Icons
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy ORM, JWT + bcrypt RBAC
- **Database:** PostgreSQL 16 (`database/schema.sql` & `docker-compose.yml`), with a **transparent local SQLite fallback** when PostgreSQL isn't running locally (clearly surfaced in `/api/health` and the top UI banner)
- **AI & Orchestration:** Google Gemini (`langchain-google-genai`) orchestrated via **LangGraph** (`StateGraph` + `MemorySaver`), with **6 connected agents** and **transparent simulated fallback mode** if `GEMINI_API_KEY` is unset or temporarily unavailable
- **RAG Knowledge Base:** TF-IDF cosine-similarity retrieval over `knowledge_documents` (municipal SOPs, department scopes, SLA policies, privacy rules) with document staleness detection
- **Custom Python Tools (`backend/app/tools/`):**
  1. `ComplaintDatabaseTool` — unique ID generation, safe complaint queries & summaries
  2. `DuplicateDetectionTool` — TF-IDF + token Jaccard + category/ward similarity scoring
  3. `KnowledgeRAGTool` — municipal guideline retrieval with verification-date checks
  4. `SLACalculatorTool` — priority classification & SLA deadline calculation
  5. `DepartmentDirectoryTool` — active department matching & least-loaded officer suggestion
  6. `EscalationCheckTool` — overdue/SLA-breached monitoring & escalation recommendations

### 6 Connected LangGraph AI Agents
1. **Complaint Understanding Agent** — Parses natural-language English/Hindi/Hinglish complaints, detects & redacts PII (Aadhaar, PAN, OTP, bank/IFSC, passwords), validates input, and asks clarifying questions if location or details are missing.
2. **Complaint Classification Agent** — Classifies complaints into `potholes`, `garbage`, `streetlights`, `drainage`, `water_supply`, `illegal_dumping`, or `other` using RAG guidelines + Gemini (or clearly-labeled rules fallback).
3. **Department Routing Agent** — Maps grievances to the correct municipal department and suggests the least-loaded available officer.
4. **Duplicate Detection Agent** — Flags similar open complaints (`>=50%` similarity) for human admin review.
5. **Priority and SLA Agent** — Assigns `low`, `medium`, `high`, or `critical` priority and SLA deadline; triggers human approval on critical hazards.
6. **Resolution and Escalation Agent** — Monitors queue overdue status, drafts bilingual citizen status updates, and enforces the human-confirmation gate (never auto-resolves without authorized review).

### Database Tables (`database/schema.sql`)
`users`, `departments`, `officers`, `complaints`, `assignments`, `complaint_status_history`, `duplicate_complaints`, `feedback`, `notifications`, `ai_agent_logs`, `knowledge_documents`, `chat_sessions`

---

## Quick Start

### 1. Start PostgreSQL (Recommended)
```bash
docker-compose up -d
```
*(If PostgreSQL isn't running locally, the backend safely falls back to `backend/civic_grievance_demo.db` SQLite and transparently labels it in the UI & `/api/health`.)*

### 2. Configure Environment Variables
Copy `.env.example` to `backend/.env` and optionally add your `GEMINI_API_KEY`:
```env
DATABASE_URL=postgresql://civic_admin:civic_dev_password_change_me@localhost:5432/civic_grievance
SECRET_KEY=replace-with-a-strong-random-secret-key
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Run the Backend
```bash
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs` • Health: `http://localhost:8000/api/health`

### 4. Run the Frontend
```bash
cd frontend
npm run dev
```
App URL: `http://localhost:5173`

*(On Windows systems without global Node.js, you can also use the provided `start_frontend.bat` and `start_backend.bat` scripts.)*

---

## Demo Accounts (Clearly Labeled Unofficial Demo Credentials)

| Role | Email | Password | Access |
|---|---|---|---|
| **Citizen** | `citizen@civicops.demo` | `Citizen@123` | Submit, chatbot, track, dashboard, feedback |
| **Citizen (Hindi)** | `priya@civicops.demo` | `Citizen@123` | Submit, Hindi chatbot, track, dashboard |
| **Officer (Roads)** | `officer.roads@civicops.demo` | `Officer@123` | Admin Ops (assign/update/confirm resolution), Analytics |
| **Admin** | `admin@civicops.demo` | `Admin@123` | Full Ops, Human Approvals, Duplicate Review, Depts & Officers |

Sample demo tracking IDs: `GRV-2026-1001` (Pothole), `GRV-2026-1002` (Overdue Garbage - HI), `GRV-2026-1003` (Resolved Streetlight), `GRV-2026-1004` (Escalated Drainage), `GRV-2026-1005` (Critical Water Pipe Burst), `GRV-2026-1007` (Pending Duplicate Review).

---

## Running Automated Scenario Tests

Covers all **7 required scenarios**:
1. Normal pothole complaint
2. Duplicate complaint detection
3. Missing information clarification
4. Invalid complaint input & PII redaction guard
5. High-priority / critical hazard complaint
6. AI & database failure resilience
7. Unauthorized dashboard access (401/403) + resolution confirmation gate + Hindi chatbot memory

```bash
.\backend\.venv\Scripts\pytest.exe backend\tests\test_scenarios.py -v
```
