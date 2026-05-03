# Helix SROP — AI Support Concierge [VANSHITA CHAUHAN]

A stateful RAG orchestration pipeline for Helix support built with FastAPI, Google ADK, SQLite, and Chroma. The system handles both documentation-based support questions and account/build lookups in a single persistent conversation.

## Setup

### Requirements

- Python 3.11+
- `uv`
- A Google AI Studio API key in `.env`

### Install

```bash
git clone <your-repo>
cd helix-srop
uv sync
cp .env.example .env
```

Update `.env` with your local values:

```env
GOOGLE_API_KEY=your-google-api-key
DATABASE_URL=sqlite+aiosqlite:///./helix_srop.db
CHROMA_PERSIST_DIR=./chroma_db
ADK_MODEL=gemini-2.0-flash
LLM_TIMEOUT_SECONDS=30
TOOL_TIMEOUT_SECONDS=10
APP_ENV=development
LOG_LEVEL=INFO
SECRET_KEY=change-me-in-prod
```

### Ingest docs and run server

```bash
uv run python -m app.rag.ingest --path docs/
uv run uvicorn app.main:app --reload
```

### Run tests

```bash
uv run pytest -q
```

## Quick Test

Create a session:

```bash
SESSION=$(curl -s -X POST localhost:8000/v1/sessions \
  -H "Content-Type: application/json" \
  -d '{"user_id": "u_demo", "plan_tier": "pro"}' | jq -r .session_id)
```

Ask a knowledge question:

```bash
curl -s -X POST localhost:8000/v1/chat/$SESSION \
  -H "Content-Type: application/json" \
  -d '{"content": "How do I rotate a deploy key?"}' | jq .
```

Ask an account question in the same session:

```bash
curl -s -X POST localhost:8000/v1/chat/$SESSION \
  -H "Content-Type: application/json" \
  -d '{"content": "Show me my last 3 failed builds"}' | jq .
```

Fetch the trace for a turn:

```bash
curl -s localhost:8000/v1/traces/<trace_id> | jq .
```

## API

### `POST /v1/sessions`

Creates a new session.

Request:

```json
{
  "user_id": "u_demo",
  "plan_tier": "pro"
}
```

Response:

```json
{
  "session_id": "..."
}
```

### `POST /v1/chat/{session_id}`

Runs one chat turn through the orchestration pipeline.

Request:

```json
{
  "content": "How do I rotate a deploy key?"
}
```

Response:

```json
{
  "reply": "According to [chunk_xxx] ...",
  "routed_to": "KnowledgeAgent",
  "trace_id": "..."
}
```

### `GET /v1/traces/{trace_id}`

Returns the structured trace for one turn.

## Architecture

```text
POST /v1/chat/{session_id}
         │
         ▼
┌───────────────────────────────┐
│ SROP Pipeline                 │
│ 1. Load session from SQLite   │
│ 2. Load persisted state       │
│ 3. Run ADK root orchestrator  │
│ 4. Route via AgentTool        │
│ 5. Save updated state         │
│ 6. Write trace row            │
└───────────────┬───────────────┘
                │
      ┌─────────┴─────────┐
      ▼                   ▼
┌───────────────┐   ┌───────────────┐
│ KnowledgeAgent│   │ AccountAgent  │
│ search_docs   │   │ recent builds │
│ Chroma RAG    │   │ acct status   │
└───────┬───────┘   └───────┬───────┘
        ▼                   ▼
  Chroma vector store    SQLite / mock tools

Persistence tables:
- sessions
- messages
- agent_traces
```

## Design Decisions

### State persistence

I used explicit DB-backed session state stored in the `sessions` table (`state_json` + `turn_count`). This keeps `user_id`, `plan_tier`, `last_agent`, and recent results available across requests and process restarts. I chose this approach because it is simple, inspectable, easy to test, and directly satisfies the assignment’s restart-survival requirement.

### ADK orchestration

The root agent is implemented with Google ADK and routes through the required `AgentTool` pattern to `KnowledgeAgent` and `AccountAgent`. I kept routing inside the ADK tool-selection flow rather than parsing model text output, because the assignment explicitly penalizes string-based routing.

### Chunking strategy

I used heading-aware chunking with a soft chunk-size cap. This preserves section-level semantics from markdown docs while keeping chunks small enough for retrieval and citation. Chunk IDs are deterministic so re-ingest does not create duplicates.

### Vector store choice

I chose Chroma because it is lightweight, easy to persist locally, and specifically recommended by the assignment. It fits well for a take-home project where setup time and simplicity matter.

### Tracing

Each turn writes one `agent_traces` row containing the routed specialist, tool calls, retrieved chunk IDs, latency, and final response. This makes the trace endpoint useful for debugging incorrect routing, poor retrieval, or missing citations.

## Persistence Model

### `sessions`
Stores:
- `session_id`
- `user_id`
- `plan_tier`
- `state_json`
- `turn_count`

### `messages`
Stores:
- user and assistant messages for each session

### `agent_traces`
Stores:
- `trace_id`
- `session_id`
- `routed_to`
- `tool_calls`
- `retrieved_chunk_ids`
- `latency_ms`
- `response_text`

## RAG Flow

1. `python -m app.rag.ingest --path docs/`
2. Markdown files are parsed and chunked.
3. Frontmatter metadata such as `product_area` and `title` is extracted.
4. Chunks are embedded and upserted into Chroma using stable chunk IDs.
5. `search_docs(query, k)` performs top-k retrieval.
6. `KnowledgeAgent` answers using retrieved chunks and cites chunk IDs inline.

## Error Handling

- All route handlers are `async def`.
- LLM execution is wrapped with `asyncio.wait_for`.
- Session lookup failures return `SESSION_NOT_FOUND` with HTTP 404.
- LLM timeouts return `UPSTREAM_TIMEOUT` with HTTP 504.
- Exceptions are not silently swallowed.

## Tests

The project includes:
- An integration test that posts two messages to the same session and mocks behavior at the ADK boundary.
- A unit test for `search_docs("rotate deploy key", k=3)` that checks chunk IDs and normalized scores.

Run:

```bash
uv run pytest -q
```

## Known Limitations

- The exact ADK runner/event extraction may need small adjustments depending on the installed `google-adk` version.
- Account data is mocked; the assignment allows mock internal tool data, but a production version would call real backend services.
- Retrieval score normalization from Chroma distance to a 0–1 score is approximate.
- No reranking is implemented in the base version.
- No SSE streaming, idempotency, or escalation agent is included in the base version.

## What I’d Do With More Time

- Add E1 idempotency support with `Idempotency-Key`.
- Add E2 escalation agent and `tickets` table.
- Add E3 SSE streaming for chat responses.
- Add reranking on top of retrieval.
- Add eval harness and routing-quality reporting.
- Add Docker and docker-compose for one-command local startup.
- Improve trace visualization and structured logging.

## Time Spent

| Phase | Time |
|-------|------|
| Setup + DB + FastAPI boilerplate | 30 min |
| RAG ingest + search_docs | 30 min |
| ADK agents | 40 min |
| Pipeline + state persistence | 40 min |
| Tests | 20 min |
| README | 20 min |
| **Total** | **~3 hr 20 min** |

## Extensions Completed

- [ ] E1: Idempotency
- [ ] E2: Escalation agent
- [ ] E3: Streaming SSE
- [ ] E4: Reranking
- [ ] E5: Guardrails
- [ ] E6: Docker
- [ ] E7: Eval harness

## Demo Notes

For the Loom demo:
1. Create a session.
2. Ask a knowledge question.
3. Ask an account/build question in the same session.
4. Restart `uvicorn`.
5. Continue the same session to show state persisted across restart.
6. Fetch a trace to show routing and retrieval details.
