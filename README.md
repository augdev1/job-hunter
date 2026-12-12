# Job Hunter Agent — Autonomous AI Job Discovery, Hybrid RAG & ATS Resume Engine

[![Python 3.12+](https://img.shields.io/badge/Python-3.12+-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-REST_v1-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-111111?style=flat-square)](https://langchain-ai.github.io/langgraph/)
[![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL_16-pgvector-336791?style=flat-square&logo=postgresql&logoColor=white)](https://github.com/pgvector/pgvector)
[![React 19](https://img.shields.io/badge/React_19-TypeScript-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)](https://docs.docker.com/compose/)

An autonomous, production-ready AI engineering platform for discovering, filtering, evaluating, and tailoring applications for technology job postings. Built with deterministic **LangGraph** state machines, **PostgreSQL 16 + pgvector** hybrid RAG, strict **Pydantic v2** data contracts, an isolated **ATS Resume Agent**, a **React 19 + TypeScript** operational dashboard, and an automated **Golden Dataset Eval Harness** with CI/CD pre-deploy gates.

---

## System Architecture

```mermaid
flowchart TD
    subgraph UI["Frontend Container (React 19 + TypeScript + Tailwind + Nginx :5173)"]
        RADAR["Radar de Vagas & Regional Match"]
        KANBAN["Kanban Board (new/saved/applied/discarded)"]
        LIVE["Live Hunt Runner & Source Stream"]
        OBS["Observability Telemetry"]
        PROF["Profile & RAG Editor + Presets"]
        PDF["ATS Resume Drawer & 1-Page A4 PDF Export"]
    end

    subgraph API["Backend API Container (FastAPI + Uvicorn :8010)"]
        ROUTES["REST API v1 (/health, /hunts, /jobs, /profile, /observability)"]
    end

    subgraph HUNTER["Agent 1: Job Hunter LangGraph StateGraph"]
        COL["01 Collector Node\n(SerpApi Google Jobs + Tavily Fallback\nLinkedIn/Gupy/Indeed filter + SHA-256 Dedup)"]
        PAR["02 Parser Node\n(Gemini 2.5 Flash -> ParsedJob\nasyncio.Semaphore + Tenacity Backoff)"]
        GATE["03 Rule Gatekeeper Node (0 Tokens)\n(Seniority, Regional Hybrid/Onsite,\nMax Age <= 60 Days)"]
        RAG["04 RAG Matcher Node\n(pgvector Cosine + FTS RRF -> MatchResult)"]
        PERS["05 Persistence & Notifier Node\n(PostgreSQL + Webhook/Telegram if score >= 75)"]
        DISC["Discard Logger Node\n(Non-blocking conditional error routing)"]
    end

    subgraph RESUME["Agent 2: Dedicated ATS Resume Agent (Isolated API Key)"]
        R_RET["01 Profile Retriever\n(pgvector Hybrid Search)"]
        R_WRT["02 ATS Writer Node\n(Gemini 2.5 Flash -> TailoredResume\nZero Hallucination + GitHub Repo Links)"]
        R_AUD["03 Deterministic ATS Auditor (0 Tokens)\n(Keyword Coverage, Format & Gap Guardrail)"]
    end

    subgraph DB["Storage Layer (PostgreSQL 16 + pgvector :5434)"]
        T_RUNS[("hunt_runs")]
        T_JOBS[("job_postings\n(url_hash unique)")]
        T_VEC[("profile_chunks\n(Vector 768d HNSW + GIN FTS)")]
        T_RES[("tailored_resumes\n(Cache per job_id)")]
    end

    UI -->|"Nginx Reverse Proxy (/api, /health)"| ROUTES
    ROUTES -->|"BackgroundTasks"| COL
    COL --> PAR
    PAR -->|"Valid ParsedJob"| GATE
    PAR -->|"Parse Error"| DISC
    GATE -->|"Passed Rules"| RAG
    GATE -->|"Rejected"| DISC
    RAG --> PERS
    RAG -->|"Match Error"| DISC
    PERS --> T_JOBS
    PERS --> T_RUNS
    COL <--> T_JOBS
    RAG <--> T_VEC

    PDF -->|"POST /api/v1/jobs/{id}/resume"| ROUTES
    ROUTES --> R_RET
    R_RET <--> T_VEC
    R_RET --> R_WRT --> R_AUD --> T_RES
```

---

## Core Engineering Highlights

- **Zero Unvalidated Text Between Nodes:** Every LLM call enforces strict **Pydantic v2** structured output (`ParsedJob`, `MatchResult`, `TailoredResume`) with `extra="forbid"`, `Literal` enums, and bounded numeric scores (`0..100`).
- **Free-Tier LLM Resilience:** `ResilientGeminiService` enforces `asyncio.Semaphore` concurrency limits and `tenacity` exponential backoff with jitter for transient HTTP `429`/`503` rate limits.
- **Deterministic Zero-Token Rule Gatekeeper:** Filters out disallowed seniorities (`pleno`, `senior`), non-local `hibrido`/`presencial` postings outside target regions, and expired jobs older than `MAX_JOB_AGE_DAYS=60` before spending evaluation tokens.
- **Hybrid RAG with Reciprocal Rank Fusion (RRF):** Combines `pgvector` cosine distance (`gemini-embedding-001`, 768 dimensions, HNSW index) with PostgreSQL Full-Text Search (`to_tsvector` / `plainto_tsquery`, GIN index).
- **Resilient Multi-Provider Job Search:** Supports **SerpApi (Google Jobs)** and **Tavily** (with `include_domains` targeting LinkedIn, Gupy, Indeed, Greenhouse/Lever) wrapped in `FallbackJobSearchProvider` for automatic failover on errors or empty results.
- **Dedicated ATS Resume Agent with Isolated RPM Quota:** Runs on demand via `POST /api/v1/jobs/{job_id}/resume`, supports an isolated `RESUME_GEMINI_API_KEY` (with fallback to `GEMINI_API_KEY`), caches outputs in PostgreSQL, audits ATS compliance deterministically, and exports a clean single-page A4 PDF with clickable GitHub links.
- **3-Layer Testing & Pre-Deploy Eval Harness:**
  1. `tests/unit/`: Zero-cost contract, gatekeeper, deduplication, date parser, RRF, and ATS auditor tests.
  2. `tests/integration/`: Zero-cost mocked-LLM `StateGraph`, database, and FastAPI endpoint contract tests.
  3. `tests/harness/`: Real **Gemini 2.5 Flash** evaluation harness against a Golden Dataset (`golden_jobs.json`) verifying 100% schema compliance, 0% trap false positives, score tolerance (+/- 10 pts), and ATS resume non-hallucination.

---

## API Reference (`/api/v1`)

Interactive Swagger UI is served at `http://localhost:8010/docs`.

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Verifies API availability and PostgreSQL `pgvector` connectivity |
| `POST` | `/api/v1/hunts/trigger` | Dispatches an asynchronous LangGraph hunt (`BackgroundTasks`) with optional query/source/gatekeeper overrides |
| `GET` | `/api/v1/hunts` | Lists recent hunt executions and aggregate counters |
| `GET` | `/api/v1/hunts/{run_id}` | Returns live status (`queued`, `running`, `completed`, `failed`) and job counts |
| `DELETE` | `/api/v1/hunts` / `/{run_id}` | Clears hunt history without deleting saved jobs |
| `GET` | `/api/v1/jobs` | Lists evaluated jobs with pagination (`limit`, `offset`) and filters (`run_id`, `min_score`, `seniority`, `work_model`, `is_compatible`) |
| `GET` | `/api/v1/jobs/regional-match` | Returns remote jobs anywhere OR hybrid jobs in the specified `region` (default: `manaus`) |
| `GET` | `/api/v1/jobs/{job_id}` | Returns full job details including `MatchResult`, `missing_gaps`, and `resume_highlights` |
| `PATCH` | `/api/v1/jobs/{job_id}/status` | Updates Kanban status (`new`, `saved`, `applied`, `discarded`) |
| `DELETE` | `/api/v1/jobs` / `/{job_id}` | Removes a specific job or clears all stored postings |
| `GET` / `POST` | `/api/v1/jobs/{job_id}/resume` | Retrieves cached or generates a tailored ATS resume via the dedicated Resume Agent |
| `GET` / `PUT` | `/api/v1/profile` | Reads or updates `data/profile_docs/` and triggers live `pgvector` re-ingestion |
| `GET` | `/api/v1/observability/summary` | Returns operational telemetry (success rate, avg latency, avg score, top source domains, RAG chunk count) |

---

## Quickstart (Docker Compose)

1. **Configure environment variables:**
   ```bash
   cp .env.example .env
   ```
   Fill in `GEMINI_API_KEY`, `TAVILY_API_KEY` (and optionally `SERPAPI_API_KEY` and `RESUME_GEMINI_API_KEY`).

2. **Start PostgreSQL (`pgvector`), Backend API, and Frontend:**
   ```bash
   docker compose up -d --build
   ```

3. **Ingest candidate profile documents into `pgvector`:**
   ```bash
   docker exec job-hunter-api python -m src.graph.ingest_profile
   ```

4. **Access the services:**
   - **Web Dashboard:** `http://localhost:5173`
   - **API Swagger Docs:** `http://localhost:8010/docs`
   - **Healthcheck:** `http://localhost:8010/health`

---

## Local Development, Quality Gates & CI/CD

```bash
uv venv
uv pip install -e ".[dev]"

# Static analysis and strict typing
ruff check .
ruff format --check .
mypy src/

# Zero-cost unit and integration test suites
pytest tests/unit tests/integration -v

# Real Gemini Evaluation Harness (Job Hunter + ATS Resume Agent)
pytest tests/harness -v -s

# Frontend production build
cd frontend && npm ci && npm run build
```

### GitHub Actions Workflows
- `.github/workflows/ci.yml`: Runs `ruff`, `mypy src/`, and `pytest tests/unit tests/integration` against a `pgvector/pgvector:pg16` service container on every push and PR.
- `.github/workflows/pre-deploy.yml`: Runs `pytest tests/harness` on merges to `main` using the `GEMINI_API_KEY` secret (blocking deployment if evaluation metrics fail), builds the Docker image, and runs a live `/health` smoke test.
- `.github/workflows/daily-hunt.yml`: Scheduled cron workflow to trigger daily autonomous job hunts.

---

## Project Structure

```text
job-hunter/
├── .github/workflows/
│   ├── ci.yml
│   ├── pre-deploy.yml
│   └── daily-hunt.yml
├── alembic/
│   └── versions/
│       ├── 0001_initial_schema.py
│       └── 0002_add_tailored_resumes.py
├── data/profile_docs/
│   ├── candidate_profile.md
│   └── projects_portfolio.md
├── frontend/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── src/
│       ├── api/client.ts
│       ├── components/
│       └── types/api.ts
├── src/
│   ├── api/v1/
│   ├── core/
│   ├── graph/
│   │   ├── nodes.py
│   │   ├── rag.py
│   │   ├── resume_agent.py
│   │   └── workflow.py
│   ├── models/
│   ├── schemas/
│   ├── tools/
│   └── main.py
├── tests/
│   ├── unit/
│   ├── integration/
│   └── harness/
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── pyproject.toml
```
