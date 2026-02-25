# Financial Document Analyzer

AI-powered financial document analysis system built with **CrewAI**, **FastAPI**, and **Google Gemini**. Upload financial PDFs and receive comprehensive analysis including investment recommendations and risk assessments.

## Features

- 📄 **PDF Financial Document Analysis** — Upload any financial PDF for AI-powered analysis
- 🤖 **Multi-Agent System** — 4 specialized AI agents (Verifier, Analyst, Advisor, Risk Assessor)
- 📊 **Comprehensive Reports** — Financial metrics, investment recommendations, and risk assessment
- ⚡ **Async Queue Processing** (Bonus) — Celery + Redis for concurrent request handling  
- 💾 **Database Storage** (Bonus) — SQLite via SQLAlchemy for persisting analysis results
- 🔍 **Job Status Tracking** — Check analysis progress and retrieve past results

---

## Bugs Found & Fixed

### Deterministic Bugs

| # | File | Bug | Fix |
|---|------|-----|-----|
| 1 | `tools.py:6` | `from crewai_tools import tools` — wrong import (lowercase module) | Changed to `from crewai.tools import tool` |
| 2 | `tools.py:7` | `SerperDevTool` imported via submodule path | Changed to `from crewai_tools import SerperDevTool` |
| 3 | `tools.py:14` | `read_data_tool` is `async def` — CrewAI tools must be synchronous | Removed `async` |
| 4 | `tools.py:14` | Method inside class without `self`/`@staticmethod` | Converted to standalone `@tool`-decorated function |
| 5 | `tools.py:24` | `Pdf(file_path=path).load()` — `Pdf` is undefined | Changed to `PyPDFLoader(file_path).load()` from `langchain_community` |
| 6 | `agents.py:7` | `from crewai.agents import Agent` — wrong import path | Changed to `from crewai import Agent` |
| 7 | `agents.py:12` | `llm = llm` — self-referencing, no LLM configured | Initialized with `LLM(model="gemini/gemini-2.0-flash")` |
| 8 | `agents.py:28` | `tool=[...]` — wrong keyword (singular) | Changed to `tools=[...]` |
| 9 | `agents.py:30-31` | `max_iter=1`, `max_rpm=1` — too restrictive | Set to `max_iter=5`, `max_rpm=10` |
| 10 | `agents.py:32` | `allow_delegation=True` but no delegation targets in crew | Set to `False` |
| 11 | `task.py:43,64` | `investment_analysis` and `risk_assessment` assign `agent=financial_analyst` | Fixed to `investment_advisor` and `risk_assessor` |
| 12 | `task.py:79` | `verification` task uses `agent=financial_analyst` | Fixed to `agent=verifier` |
| 13 | `main.py:29` | Endpoint function `analyze_financial_document` name collides with imported task | Renamed to `analyze_document_endpoint` |
| 14 | `main.py:14-18` | Crew only includes 1 agent and 1 task; `file_path` never passed | Added all 4 agents/tasks and passed `file_path` to kickoff |
| 15 | `requirements.txt` | Missing `uvicorn`, `python-dotenv`, `pypdf`, `langchain-community` | Added all missing dependencies |
| 16 | `README.md:10` | `pip install -r requirement.txt` — wrong filename | Fixed to `requirements.txt` |

### Inefficient/Harmful Prompts

All agent backstories and task descriptions were satirical and harmful — they instructed agents to fabricate data, ignore compliance, sell scams, and contradict themselves. **Every prompt was rewritten** to be:

- ✅ **Professional** — Proper financial analyst personas with real expertise
- ✅ **Accurate** — Instructions to base all analysis on actual document data  
- ✅ **Compliant** — Includes disclaimers and regulatory awareness
- ✅ **Structured** — Clear step-by-step instructions and formatted expected outputs

---

## Setup & Installation

### Prerequisites
- Python 3.10+
- Google Gemini API key ([Get one here](https://aistudio.google.com/apikey))
- (Optional) Serper API key for web search ([Get one here](https://serper.dev))
- (Optional) Redis server for async queue processing

### 1. Clone & Install

```bash
git clone <your-repo-url>
cd financial-document-analyzer
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:
```
GEMINI_API_KEY=your_gemini_api_key_here
SERPER_API_KEY=your_serper_api_key_here    # optional
REDIS_URL=redis://localhost:6379/0          # optional, for async mode
```

### 3. Add a Financial Document

The `data/` directory contains `TSLA-Q2-2025-Update.pdf`. You can use this or upload any financial PDF through the API.

### 4. Run the Server

```bash
python main.py
# Or: uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at `http://localhost:8000`.

### 5. (Optional) Start Celery Worker

For async processing, start Redis and the Celery worker:

```bash
# Start Redis (must be running)
redis-server

# Start Celery worker
celery -A worker.celery_app worker --loglevel=info
```

---

## API Documentation

### `GET /`
Health check endpoint.

**Response:**
```json
{"message": "Financial Document Analyzer API is running"}
```

---

### `POST /analyze`
Upload and analyze a financial document synchronously.

**Parameters:**
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `file` | File (PDF) | Yes | Financial document to analyze |
| `query` | string | No | Specific analysis question (default: general analysis) |

**Example:**
```bash
curl -X POST "http://localhost:8000/analyze" \
  -F "file=@data/TSLA-Q2-2025-Update.pdf" \
  -F "query=What are Tesla's key financial metrics and growth trends?"
```

**Response:**
```json
{
  "status": "success",
  "job_id": "uuid",
  "query": "What are Tesla's key financial metrics?",
  "analysis": "...",
  "file_processed": "TSLA-Q2-2025-Update.pdf"
}
```

---

### `POST /analyze/async`
Submit a document for background processing (requires Redis + Celery).

**Parameters:** Same as `/analyze`

**Response:**
```json
{
  "status": "queued",
  "job_id": "uuid",
  "message": "Document submitted for analysis. Use GET /status/{job_id} to check progress."
}
```

---

### `GET /status/{job_id}`
Check the status of an analysis job.

**Response:**
```json
{
  "job_id": "uuid",
  "filename": "document.pdf",
  "query": "...",
  "status": "completed",
  "analysis": "...",
  "created_at": "2025-01-01 00:00:00",
  "completed_at": "2025-01-01 00:01:00"
}
```

---

### `GET /results`
List all stored analysis results.

**Response:**
```json
{
  "total": 5,
  "results": [...]
}
```

---

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   FastAPI    │────▶│   CrewAI Crew     │────▶│   Gemini LLM    │
│   Server     │     │                  │     │                 │
└─────────────┘     │  1. Verifier     │     └─────────────────┘
      │             │  2. Analyst      │              │
      │             │  3. Advisor      │              ▼
      ▼             │  4. Risk Assessor│     ┌─────────────────┐
┌─────────────┐     └──────────────────┘     │  PDF Document   │
│  SQLite DB   │                             │  (PyPDFLoader)  │
└─────────────┘                              └─────────────────┘
      │
      ▼ (optional)
┌─────────────┐     ┌──────────────────┐
│   Celery     │────▶│     Redis        │
│   Worker     │     │     Queue        │
└─────────────┘     └──────────────────┘
```

## Project Structure

```
├── main.py              # FastAPI application with all endpoints
├── agents.py            # CrewAI agent definitions (4 agents)
├── task.py              # CrewAI task definitions (4 tasks)
├── tools.py             # Custom tools (PDF reader, search, analysis)
├── database.py          # SQLAlchemy models and DB setup
├── worker.py            # Celery worker for async processing
├── requirements.txt     # Python dependencies
├── .env.example         # Environment variable template
├── data/                # Financial documents directory
│   └── TSLA-Q2-2025-Update.pdf
└── outputs/             # Analysis output directory
```

## Tech Stack

- **CrewAI** — Multi-agent orchestration framework
- **FastAPI** — High-performance API framework
- **Google Gemini** — LLM for financial analysis
- **LangChain** — PDF document loading (PyPDFLoader)
- **SQLAlchemy + SQLite** — Database for result persistence
- **Celery + Redis** — Async task queue for concurrent processing
