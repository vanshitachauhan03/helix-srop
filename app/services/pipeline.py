from __future__ import annotations

from time import perf_counter

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.adk_runner import ADKRunner
from app.services.repositories import SessionRepository, TraceRepository


async def run_chat_turn(
    *,
    db: AsyncSession,
    session_id: str,
    content: str,
    runner: ADKRunner,
) -> tuple[str, str, str]:
    session_repo = SessionRepository(db)
    trace_repo = TraceRepository(db)

    session = await session_repo.get_session(session_id)
    if session is None:
        raise ValueError("SESSION_NOT_FOUND")

    await session_repo.add_message(session_id=session_id, role="user", content=content)

    state = {**session.state_json}
    started = perf_counter()

    result = await runner.run(message=content, session_state=state)

    latency_ms = int((perf_counter() - started) * 1000)

    new_state = {
        **state,
        "last_agent": result.routed_to,
        "turn_count": int(state.get("turn_count", 0)) + 1,
        "recent_results": result.tool_calls[-1]["result"] if result.tool_calls else [],
    }

    await session_repo.add_message(session_id=session_id, role="assistant", content=result.reply)
    await session_repo.save_state(session, new_state)

    trace = await trace_repo.create_trace(
        session_id=session_id,
        routed_to=result.routed_to,
        tool_calls=result.tool_calls,
        retrieved_chunk_ids=result.retrieved_chunk_ids,
        latency_ms=latency_ms,
        response_text=result.reply,
    )

    return result.reply, result.routed_to, trace.trace_id