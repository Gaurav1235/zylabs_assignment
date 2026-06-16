# AI Research Copilot

An AI-powered tool that helps sellers prepare for meetings by researching a company and generating a structured sales briefing. Built with LangGraph, FastAPI, and React.

## Features

- **Session-based research** — create a session with company name, website, and meeting objective
- **LangGraph multi-node workflow** — Planner → Research → Analysis → Quality Check → Report Generation with conditional retry loops
- **Real-time progress** — live workflow node-by-node updates via Server-Sent Events
- **Structured briefing** — company overview, products, target customers, business signals, risks, discovery questions, outreach strategy, unknowns, and sources
- **Follow-up chat** — ask questions about the report, backed by the research context
- **Session history** — all sessions and reports persisted, fully resumable after server restart
- **Provider-agnostic** — works with Anthropic Claude or OpenAI by changing two env vars

---

## Quick Start (Docker Compose)

### 1. Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- An [Anthropic API key](https://console.anthropic.com/) (or OpenAI)
- A [Tavily API key](https://tavily.com/) — free tier available

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env and fill in your API keys
```

`.env` file:
```
LLM_PROVIDER=anthropic
MODEL_NAME=claude-sonnet-4-6
ANTHROPIC_API_KEY=sk-ant-...
TAVILY_API_KEY=tvly-...
```

### 3. Run

```bash
docker compose up --build
```

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API docs: http://localhost:8000/docs

---

## Local Development (without Docker)

### Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in API keys
mkdir -p data
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env        # VITE_API_URL=http://localhost:8000
npm run dev                 # http://localhost:5173
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/sessions` | Create a new research session |
| GET | `/api/sessions` | List all sessions |
| GET | `/api/sessions/{id}` | Session detail + latest run + report |
| POST | `/api/sessions/{id}/runs` | Start the research workflow |
| GET | `/api/sessions/{id}/runs/{run_id}/events` | SSE stream of workflow progress |
| GET | `/api/sessions/{id}/report` | Final report JSON |
| POST | `/api/sessions/{id}/chat` | Send a follow-up message |
| GET | `/api/sessions/{id}/chat` | Chat history |

Full interactive docs at `/docs` when the backend is running.

---

## Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, TypeScript, Vite 5, Tailwind CSS |
| Backend | Python 3.11, FastAPI, uvicorn |
| AI Workflow | LangGraph 0.2, LangChain 0.3 |
| LLM | Anthropic Claude (default) or OpenAI |
| Research | Tavily search API + website scraping (BeautifulSoup) |
| Persistence | SQLAlchemy + SQLite (data/ volume) |
| Checkpointing | LangGraph AsyncSqliteSaver |
| Container | Docker Compose |

---

## Project Structure

```
backend/app/
  main.py                    FastAPI app + lifespan
  config.py                  Pydantic Settings (all config from env)
  models.py / schemas.py     ORM models + Pydantic schemas
  routers/
    sessions.py              Session CRUD
    workflow.py              Run trigger + SSE streaming
    chat.py                  Follow-up chat
  services/
    llm.py                   Provider-agnostic LLM factory
    research_tools.py        Tavily search + website scraper
    chat_service.py          Chat reply generation
    workflow/
      state.py               ResearchState TypedDict
      graph.py               Graph assembly + AsyncSqliteSaver
      nodes/                 One file per LangGraph node
      prompts.py             Prompt templates

frontend/src/
  pages/                     SessionListPage, SessionDetailPage
  components/                WorkflowProgress, ReportView, ChatPanel, ...
  api/                       HTTP client, SSE hook
  types.ts                   Shared TypeScript types
```

---

## Additional Documentation

- [Architecture](docs/architecture.md)
- [Engineering Decisions](docs/engineering-decisions.md)
- [Product Improvements](docs/product-improvements.md)
