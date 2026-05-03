from pydantic import BaseModel


class TraceResponse(BaseModel):
    trace_id: str
    session_id: str
    routed_to: str
    tool_calls: list[dict]
    retrieved_chunk_ids: list[str]
    latency_ms: int
    response_text: str