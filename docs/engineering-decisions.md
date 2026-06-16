# Engineering Decisions

## Decision 1: Provider-agnostic LLM via LangChain's `init_chat_model`

### Decision
Use `langchain.chat_models.init_chat_model(model, model_provider=...)` as the single entry point for all LLM calls, driven entirely by environment variables (`LLM_PROVIDER`, `MODEL_NAME`).

### Alternatives Considered
- **Hardcode Anthropic SDK directly** — simpler, fewer dependencies, but locks every node to one provider with no escape hatch.
- **LiteLLM** — wider provider support with a unified interface, but adds another abstraction layer and LiteLLM's versioning is historically unstable.
- **OpenAI SDK as default** — common in LangGraph tutorials but imposes cost/performance constraints that Anthropic Claude addresses better for structured output tasks.

### Tradeoffs Made
LangChain adds a thin abstraction layer (an extra transitive dependency graph). The payoff: every node uses `.with_structured_output(PydanticModel)` uniformly regardless of provider, and swapping from Anthropic to OpenAI requires only two env var changes. For a production product serving enterprise customers, the ability to optimize provider per cost/latency tier or fall back during API outages is worth the abstraction cost.

The single `services/llm.py:get_chat_model()` function is the only place that reads provider config, keeping the coupling surface minimal.

---

## Decision 2: SQLite + LangGraph AsyncSqliteSaver for persistence and checkpointing

### Decision
Use SQLite for both the application database (sessions, reports, chat) and LangGraph checkpointing (`AsyncSqliteSaver`), mounted as a Docker volume.

### Alternatives Considered
- **PostgreSQL** — true production database with concurrent write support, row-level locking, and well-supported async drivers (`asyncpg`). Required as a separate Docker Compose service.
- **In-memory checkpointing (MemorySaver)** — simplest; good for demos but kills recoverability on restart.
- **Redis** — viable for pub/sub and short-lived workflow state, but not for structured relational data like sessions and reports.

### Tradeoffs Made
SQLite with `check_same_thread=False` and SQLAlchemy's sync session factory is entirely sufficient for a single-process deployment. `AsyncSqliteSaver` (backed by aiosqlite) slots naturally into the async FastAPI/LangGraph event loop.

The key production signal here is **recoverability**: `AsyncSqliteSaver` checkpoints after every node. On server restart, the startup hook resumes any "running" workflow from its last saved state by calling `astream(None, config={"configurable": {"thread_id": run_id}})`. This means a LLM API timeout at node 3 doesn't force a restart from node 1 — the three minutes of Tavily searches and LLM calls already done aren't wasted.

**When to switch**: At >5 concurrent users or any horizontal scaling requirement, move to Postgres + `AsyncPG`. SQLAlchemy models are already designed for this — only the `DATABASE_URL` env var and `check_same_thread` flag need to change.

---

## Decision 3: Server-Sent Events + in-memory asyncio.Queue for real-time progress

### Decision
Use FastAPI `StreamingResponse` with SSE for the workflow progress feed, backed by a per-run `asyncio.Queue` for live events and DB-persisted `WorkflowStep` rows for replay on reconnect.

### Alternatives Considered
- **WebSockets** — bidirectional, more flexible, but more complex client code and not needed here (progress is one-way server → client). FastAPI WebSocket support is solid but SSE maps better to this use case.
- **Redis pub/sub** — the right solution for multi-worker deployments (events published to Redis channels, any worker can subscribe). Adds an infrastructure dependency.
- **Polling (`GET /status` every N seconds)** — simplest, zero frontend complexity, but wastes connections and introduces latency proportional to the polling interval.

### Tradeoffs Made
SSE via `EventSource` is natively supported in browsers with automatic reconnection. The `asyncio.Queue` per run_id fan-out works perfectly for a single-process uvicorn instance. Persisting events to `WorkflowStep` rows as they arrive means a late-connecting SSE client (e.g. the user navigated away and came back) gets a full replay of prior steps from DB before the live queue, with no missed events.

The known limitation: if uvicorn is launched with `--workers 2`, in-memory queues are per-process. The publisher and subscriber may be on different workers. This is noted as the highest-priority infrastructure upgrade path: replace `_subscribers: dict[str, list[Queue]]` with Redis pub/sub channels.

---

## Top Technical Debt Items

1. **No database migrations** — `Base.metadata.create_all()` at startup means schema changes require dropping and recreating tables. Alembic should be added before any production deployment where data preservation matters.

2. **Sync SQLAlchemy in async handlers** — DB calls in FastAPI route handlers and background tasks block the event loop momentarily (acceptable for fast SQLite operations, not for Postgres). Switch to SQLAlchemy async engine + `asyncpg` driver when adding Postgres.

3. **In-memory pub/sub** — the `_subscribers` dict is process-local. Multi-worker deployments need Redis pub/sub for SSE fan-out (as described in Decision 3).

4. **No authentication** — sessions are open to any caller. Adding JWT-based auth (or Clerk/Auth0) is the prerequisite for any team/multi-tenant product.

5. **Naive content truncation in research node** — long pages are truncated to 5,000 chars by character count. A relevance-based extraction (e.g. finding the most information-dense paragraphs) would improve research quality for large sites.

---

## Biggest Technical Risk

**LLM output quality variance.** The analysis and quality_check nodes use structured output (`with_structured_output(PydanticModel)`), which LangChain enforces via tool-calling. However, the actual *quality* of the structured content depends on the LLM correctly interpreting ambiguous research material. If the source material is thin (e.g. a stealth startup with no press coverage), the model may produce plausible-sounding but ungrounded output that passes the quality check.

Mitigations in place:
- Low temperature (0.0) for structured output nodes
- Quality check explicitly asks the LLM to assess grounding and flag unsupported claims
- The `quality_issues` / `unknowns` section surfaces gaps transparently to the user

Remaining gap: no factual grounding verification (e.g. checking claims against source URLs). This would require a verification node that spot-checks key claims against raw research content — a week of work.

---

## What I Would Improve with 2 Additional Weeks

**Week 1 — Production hardening:**
- Add Alembic migrations
- Replace SQLite with PostgreSQL + SQLAlchemy async
- Add Redis pub/sub for SSE fan-out (enabling multiple uvicorn workers)
- Add JWT authentication and per-user session isolation
- Write integration tests covering the full workflow execution path

**Week 2 — Product improvements:**
- CRM integration (Salesforce/HubSpot): pull account data before research, push report as a CRM activity
- PDF export of the final briefing
- Research quality signals: confidence scores per section, source quality indicators
- Competitor analysis node: identify and contrast top competitors, generating differentiation talking points
