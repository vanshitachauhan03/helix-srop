from __future__ import annotations

from google.adk.agents import LlmAgent
from google.adk.tools.agent_tool import AgentTool

from app.core.config import settings
from app.rag.store import search_docs
from app.services.account_tools import get_account_status, get_recent_builds


def build_knowledge_agent() -> LlmAgent:
    return LlmAgent(
        name="knowledge_agent",
        model=settings.llm_model,
        instruction=(
            "You are the KnowledgeAgent for Helix support. "
            "Answer only from the retrieved product docs. "
            "Always call search_docs first. "
            "Every factual answer must cite chunk IDs inline like [chunk_abc123]. "
            "If retrieval is weak, say you do not have enough support in the docs."
        ),
        tools=[search_docs],
    )


def build_account_agent() -> LlmAgent:
    return LlmAgent(
        name="account_agent",
        model=settings.llm_model,
        instruction=(
            "You are the AccountAgent for Helix support. "
            "Use the provided tools to answer account questions. "
            "Do not ask again for user_id if it is already present in the session context."
        ),
        tools=[get_recent_builds, get_account_status],
    )


def build_root_agent() -> LlmAgent:
    knowledge_agent = build_knowledge_agent()
    account_agent = build_account_agent()

    return LlmAgent(
        name="srop_root",
        model=settings.llm_model,
        instruction=(
            "You are the Helix Support Concierge root orchestrator. "
            "Route knowledge/documentation questions to knowledge_agent. "
            "Route account/build/status questions to account_agent. "
            "Prefer the previously used specialist for follow-ups when the user message is elliptical. "
            "Use specialist tools rather than answering directly."
        ),
        tools=[
            AgentTool(agent=knowledge_agent),
            AgentTool(agent=account_agent),
        ],
    )