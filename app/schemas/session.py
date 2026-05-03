from pydantic import BaseModel


class CreateSessionRequest(BaseModel):
    user_id: str
    plan_tier: str


class CreateSessionResponse(BaseModel):
    session_id: str