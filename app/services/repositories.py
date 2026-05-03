from __future__ import annotations

import uuid
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AgentTraceModel, MessageModel, SessionModel


class SessionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_session(self, user_id: str, plan_tier: str) -> SessionModel:
        state = {
            "user_id": user_id,
            "plan_tier": plan_tier,
            "last_agent": None,
            "recent_results": [],
            "turn_count": 0,
        }

        model = SessionModel(
            session_id=str(uuid.uuid4()),
            user_id=user_id,
            plan_tier=plan_tier,
            state_json=state,
            turn_count=0,
        )

        self.db.add(model)
        await self.db.commit()
        await self.db.refresh(model)
        return model

    async def get_session(self, session_id: str) -> SessionModel | None:
        result = await self.db.execute(
            select(SessionModel).where(SessionModel.session_id == session_id)
        )
        return result.scalar_one_or_none()

    async def add_message(self, session_id: str, role: str, content: str) -> None:
        message = MessageModel(
            session_id=session_id,
            role=role,
            content=content,
        )
        self.db.add(message)
        await self.db.commit()

    async def save_state(self, session: SessionModel, new_state: dict) -> None:
        session.state_json = new_state
        session.turn_count = int(new_state.get("turn_count", 0))
        await self.db.commit()


class TraceRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_trace(
        self,
        *,
        session_id: str,
        routed_to: str,
        tool_calls: list[dict],
        retrieved_chunk_ids: list[str],
        latency_ms: int,
        response_text: str,
    ) -> AgentTraceModel:
        trace = AgentTraceModel(
            trace_id=str(uuid.uuid4()),
            session_id=session_id,
            routed_to=routed_to,
            tool_calls=tool_calls,
            retrieved_chunk_ids=retrieved_chunk_ids,
            latency_ms=latency_ms,
            response_text=response_text,
        )

        self.db.add(trace)
        await self.db.commit()
        await self.db.refresh(trace)
        return trace

    async def get_trace(self, trace_id: str) -> AgentTraceModel | None:
        result = await self.db.execute(
            select(AgentTraceModel).where(AgentTraceModel.trace_id == trace_id)
        )
        return result.scalar_one_or_none()