# Architecture

## System Overview

```
User Browser
    │
    ▼
React SPA (port 3000)
    │  Axios (REST)   │  EventSource (SSE)
    ▼                 ▼
FastAPI Backend (port 8000)
    │
    ├── Session API (CRUD)
    ├── Workflow API (trigger + SSE stream)
    ├── Chat API
    │
    ├── SQLAlchemy ──────► SQLite (data/app.db)
    │                       Sessions, WorkflowRuns,
    │                       WorkflowSteps, Reports, ChatMessages
    │
    └── LangGraph ──────► AsyncSqliteSaver (data/checkpoints.sqlite)
            │              Checkpoint per node per run (for recovery)
            │
            ├── Tavily Search API (external)
            ├── Website Scraper (requests + BeautifulSoup)
            └── LLM API (Anthropic Claude / OpenAI, external)
```

---

## LangGraph Workflow

The AI research workflow is the core of the product. It is a stateful graph with 5 nodes and a conditional retry loop.

```mermaid
graph TD
    START --> planner
    planner --> research
    research --> analysis
    analysis --> quality_check
    quality_check -- "issues found & budget left" --> research
    quality_check -- "passed or max iterations" --> report_generation
    report_generation --> END
```

### Graph Shape

```
START → planner → research → analysis → quality_check ─┬─ report_generation → END
                      ▲                                  │ (quality passed or retries exhausted)
                      └────────────────────────────────(retry with refined queries)
```

### Nodes

| Node | Purpose | LLM call? |
|------|---------|-----------|
| `planner` | Generates 4-6 search queries tailored to the meeting objective | Yes (structured output: `ResearchPlan`) |
| `research` | Scrapes company website + runs Tavily searches per query | No (tool calls) |
| `analysis` | Synthesizes raw research into structured briefing sections | Yes (structured output: `ExtractedBriefing`) |
| `quality_check` | Reviews draft for gaps, decides if more research is needed | Yes (structured output: `QualityAssessment`) |
| `report_generation` | Deterministic assembly of the final report from state | No |

### Shared State (`ResearchState`)

Every node reads from and writes partial updates to a single shared TypedDict. Accumulating fields use `Annotated[list, operator.add]` so state is never overwritten between loop iterations:

```python
class ResearchState(TypedDict, total=False):
    # Inputs
    session_id, company_name, website, objective

    # Built by planner, replaced each iteration by quality_check on retry
    research_plan: list[str]

    # Accumulate across iterations (Annotated[list, operator.add])
    raw_research: list[dict]
    sources: list[dict]
    logs: list[dict]
    errors: list[str]

    # Analysis output (replaced each iteration)
    extracted: dict

    # Quality check output
    quality_passed: bool
    quality_issues: list[str]
    iteration: int

    # Final
    report: dict
```

### Failure Handling

Each node's core LLM/tool calls are wrapped in `try/except`. On failure:
- `planner` → falls back to templated default queries; graph continues
- `research` → failing individual searches/scrapes are skipped and logged; node completes with whatever it gathered
- `analysis` → falls back to previous `extracted` state (if any); graph continues
- `quality_check` → "fails open" (treats draft as acceptable) to avoid blocking report delivery

This means the graph always produces a report, even if degraded.

### Recoverability

The compiled graph uses `AsyncSqliteSaver` as its checkpointer, keyed by `run_id` (`thread_id`). After each node completes, LangGraph writes a checkpoint. On server restart, the startup hook finds any `WorkflowRun` rows with `status="running"` and calls `graph.astream(None, config={"configurable": {"thread_id": run_id}})` — passing `None` as input resumes from the last persisted checkpoint, not from the beginning.

---

## Backend

### Layers

```
app/main.py          FastAPI app, CORS, lifespan (DB init + run recovery)
app/config.py        All config via environment (pydantic-settings)
app/database.py      SQLAlchemy engine/session factory
app/models.py        ORM table definitions
app/schemas.py       Pydantic request/response shapes
app/routers/         One file per domain (sessions, workflow, chat)
app/services/        Business logic (LLM factory, research tools, chat service, workflow)
```

### SSE Progress Streaming

```
POST /runs  →  creates WorkflowRun  →  asyncio.create_task(_execute_workflow(...))
                                              │
                                         for each node completion:
                                              ├── persist WorkflowStep to DB
                                              └── put event in asyncio.Queue (per run_id)

GET /runs/{id}/events → StreamingResponse
    1. Register Queue in _subscribers[run_id]
    2. Replay existing WorkflowStep rows from DB (handles late connections)
    3. Await new events from Queue until "done" event
    4. Remove Queue from _subscribers on disconnect
```

---

## Frontend

### Page Flow

```
/  SessionListPage
    ├── inline NewSessionForm → POST /api/sessions → navigate to /sessions/:id
    └── session list → click → navigate to /sessions/:id

/sessions/:id  SessionDetailPage
    ├── [created]   → "Start Research" button → POST /api/sessions/:id/runs
    │                  → open EventSource to /events → WorkflowProgress live updates
    ├── [running]   → WorkflowProgress (SSE)
    └── [completed] → tabs: Report | Follow-up Chat
```

### Key Hooks

- `useWorkflowStream(sessionId, runId)` — wraps `EventSource`, parses SSE events into step list + done state
- Session data polled via axios on page load; report fetched from session detail endpoint on workflow completion

---

## Data Model

```
sessions           ──┐
  id (PK)            │
  company_name       │
  website            │ 1-to-many
  objective          │
  status             │
  created_at         │
                     │
workflow_runs      ←─┘
  id (PK)         ──┐
  session_id (FK)   │
  status            │
  current_node      │
  iteration         │
  error             │
                    │
workflow_steps    ←─┘
  id (PK)
  run_id (FK)
  node_name
  status
  summary

reports
  id (PK)
  session_id (FK)
  run_id (FK)
  sections (JSON)

chat_messages
  id (PK)
  session_id (FK)
  role
  content
  created_at
```
