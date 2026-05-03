from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

from app.core.exceptions import UpstreamTimeoutError
from app.core.logging import logger


@dataclass
class AgentRunResult:
    routed_to: str
    reply: str
    tool_calls: list[dict[str, Any]]
    retrieved_chunk_ids: list[str]


class ADKRunner:
    def __init__(self, root_agent: Any, timeout_seconds: float) -> None:
        self.root_agent = root_agent
        self.timeout_seconds = timeout_seconds

    async def run(self, *, message: str, session_state: dict) -> AgentRunResult:
        try:
            return await asyncio.wait_for(
                self._run_impl(message=message, session_state=session_state),
                timeout=self.timeout_seconds,
            )
        except TimeoutError as exc:
            raise UpstreamTimeoutError("LLM timed out") from exc

    async def _run_impl(self, *, message: str, session_state: dict) -> AgentRunResult:
        """
        This wrapper is intentionally isolated because google-adk event APIs can vary
        a little by version. Adjust only this file if your installed SDK differs.
        """
        tool_calls: list[dict[str, Any]] = []
        retrieved_chunk_ids: list[str] = []
        routed_to = "unknown"
        final_text = ""

        # Example-compatible flow:
        # Many ADK builds expose something like:
        #   async for event in self.root_agent.run_async(input=..., session=...):
        # or a runner/session object. The assignment cares that routing happens through
        # AgentTool, not about the exact wrapper shape.
        session_payload = {
            "state": session_state,
            "messages": [{"role": "user", "content": message}],
        }

        async for event in self.root_agent.run_async(session=session_payload):
            event_dict = event.model_dump() if hasattr(event, "model_dump") else dict(event)

            if "tool_name" in event_dict:
                tool_calls.append(
                    {
                        "tool_name": event_dict.get("tool_name"),
                        "args": event_dict.get("args", {}),
                        "result": event_dict.get("result"),
                    }
                )

                tool_name = str(event_dict.get("tool_name"))
                if tool_name == "knowledge_agent":
                    routed_to = "KnowledgeAgent"
                elif tool_name == "account_agent":
                    routed_to = "AccountAgent"

                result = event_dict.get("result")
                if isinstance(result, list):
                    for item in result:
                        if isinstance(item, dict) and "chunk_id" in item:
                            retrieved_chunk_ids.append(item["chunk_id"])

            if "output_text" in event_dict and event_dict["output_text"]:
                final_text = event_dict["output_text"]

            logger.info("adk_event", event=event_dict)

        return AgentRunResult(
            routed_to=routed_to,
            reply=final_text,
            tool_calls=tool_calls,
            retrieved_chunk_ids=retrieved_chunk_ids,
        )