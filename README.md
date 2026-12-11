# Job Hunter Agent

Backend API and autonomous AI agent for searching, filtering, and evaluating technology job postings using FastAPI, LangGraph, Google Gemini (`gemini-2.5-flash`), and PostgreSQL 16 with `pgvector`.

## Architecture

- **API Layer (`src/api/`)**: Versioned REST API (`/api/v1`) with OpenAPI/Swagger documentation, CORS configuration, and background execution.
- **Data Contracts (`src/schemas/`)**: Strict Pydantic v2 schemas (`ParsedJob`, `MatchResult`, API DTOs, LangGraph state).
- **Orchestration (`src/graph/`)**: Deterministic LangGraph `StateGraph` with Collector, Parser, Rule Gatekeeper, RAG Matcher, and Persistence & Notifier nodes.
- **Infrastructure (`src/core/`, `src/models/`)**: Async SQLAlchemy 2.0 + `pgvector` hybrid search, Alembic migrations, Gemini client with `asyncio.Semaphore` concurrency limiting and exponential backoff retries, and optional LangSmith / Arize Phoenix observability.
- **Tools (`src/tools/`)**: Decoupled job search providers (Tavily, SerpApi) and notification channels (Log, Webhook, Telegram).

## Local Development

```bash
cp .env.example .env
docker compose up -d db
uv venv
uv pip install -e ".[dev]"
alembic upgrade head
uvicorn src.main:app --reload
```

## Quality Checks and Testing

```bash
ruff check .
ruff format --check .
mypy src/
pytest tests/unit tests/integration
```

To run the evaluation harness against the real Gemini API:

```bash
GEMINI_API_KEY=your_key pytest tests/harness -v
```
