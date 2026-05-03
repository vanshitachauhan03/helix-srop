from app.agents.adk_runner import ADKRunner
from app.agents.factory import build_root_agent
from app.core.config import settings


def get_runner() -> ADKRunner:
    root_agent = build_root_agent()
    return ADKRunner(root_agent=root_agent, timeout_seconds=settings.llm_timeout_seconds)