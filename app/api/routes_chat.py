from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.services.repositories import SessionRepository, TraceRepository

router = APIRouter()


class CreateSessionRequest(BaseModel):
    user_id: str
    plan_tier: str


class CreateSessionResponse(BaseModel):
    session_id: str


class ChatRequest(BaseModel):
    content: str


class ChatResponse(BaseModel):
    reply: str
    routed_to: str
    trace_id: str


class TraceResponse(BaseModel):
    trace_id: str
    session_id: str
    routed_to: str
    tool_calls: list[dict]
    retrieved_chunk_ids: list[str]
    latency_ms: int
    response_text: str


@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/v1/sessions", response_model=CreateSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: CreateSessionRequest,
    db: AsyncSession = Depends(get_db),
) -> CreateSessionResponse:
    repo = SessionRepository(db)
    session = await repo.create_session(user_id=payload.user_id, plan_tier=payload.plan_tier)
    return CreateSessionResponse(session_id=session.session_id)


@router.post("/v1/chat/{session_id}", response_model=ChatResponse)
async def chat(
    session_id: str,
    payload: ChatRequest,
    db: AsyncSession = Depends(get_db),
) -> ChatResponse:
    repo = SessionRepository(db)
    session = await repo.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="SESSION_NOT_FOUND")

    return ChatResponse(
        reply="Temporary chat route wired successfully.",
        routed_to="KnowledgeAgent",
        trace_id="temp-trace-id",
    )


@router.get("/v1/traces/{trace_id}", response_model=TraceResponse)
async def get_trace(
    trace_id: str,
    db: AsyncSession = Depends(get_db),
) -> TraceResponse:
    repo = TraceRepository(db)
    trace = await repo.get_trace(trace_id)
    if trace is None:
        raise HTTPException(status_code=404, detail="TRACE_NOT_FOUND")

    return TraceResponse(
        trace_id=trace.trace_id,
        session_id=trace.session_id,
        routed_to=trace.routed_to,
        tool_calls=trace.tool_calls,
        retrieved_chunk_ids=trace.retrieved_chunk_ids,
        latency_ms=trace.latency_ms,
        response_text=trace.response_text,
    )