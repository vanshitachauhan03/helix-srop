import pytest

from app.agents.adk_runner import AgentRunResult


class FakeRunner:
    def __init__(self) -> None:
        self.calls = 0

    async def run(self, *, message: str, session_state: dict) -> AgentRunResult:
        self.calls += 1
        if self.calls == 1:
            assert session_state["user_id"] == "u_demo"
            assert session_state["plan_tier"] == "pro"
            return AgentRunResult(
                routed_to="KnowledgeAgent",
                reply="According to [chunk_abc123], rotate keys in Settings > Security.",
                tool_calls=[
                    {
                        "tool_name": "search_docs",
                        "args": {"query": message, "k": 3},
                        "result": [{"chunk_id": "chunk_abc123", "score": 0.92}],
                    }
                ],
                retrieved_chunk_ids=["chunk_abc123"],
            )

        assert session_state["last_agent"] == "KnowledgeAgent"
        assert session_state["turn_count"] == 1
        return AgentRunResult(
            routed_to="AccountAgent",
            reply="Your last builds are b_103, b_102, b_101.",
            tool_calls=[
                {
                    "tool_name": "get_recent_builds",
                    "args": {"user_id": "u_demo", "limit": 3},
                    "result": [{"build_id": "b_103"}],
                }
            ],
            retrieved_chunk_ids=[],
        )


@pytest.mark.asyncio
async def test_two_turn_session_flow(client, monkeypatch) -> None:
    from app.api import deps

    fake_runner = FakeRunner()
    monkeypatch.setattr(deps, "get_runner", lambda: fake_runner)

    session_resp = await client.post(
        "/v1/sessions",
        json={"user_id": "u_demo", "plan_tier": "pro"},
    )
    assert session_resp.status_code == 201
    session_id = session_resp.json()["session_id"]

    turn1 = await client.post(
        f"/v1/chat/{session_id}",
        json={"content": "How do I rotate a deploy key?"},
    )
    assert turn1.status_code == 200
    assert turn1.json()["routed_to"] == "KnowledgeAgent"

    turn2 = await client.post(
        f"/v1/chat/{session_id}",
        json={"content": "What about my last 3 failed builds?"},
    )
    assert turn2.status_code == 200
    assert turn2.json()["routed_to"] == "AccountAgent"