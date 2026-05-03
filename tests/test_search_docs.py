import pytest

from app.rag import store


@pytest.mark.asyncio
async def test_search_docs_returns_scores_and_chunk_ids(monkeypatch) -> None:
    class FakeCollection:
        def query(self, *, query_embeddings, n_results, include):
            return {
                "ids": [["chunk_abc123", "chunk_def456"]],
                "documents": [[
                    "Rotate deploy key in Settings > Security.",
                    "Manage build failures from the Builds page."
                ]],
                "metadatas": [[
                    {"source": "security.md", "title": "Security", "product_area": "security", "heading": "Deploy Keys"},
                    {"source": "builds.md", "title": "Builds", "product_area": "ci", "heading": "Failed Builds"},
                ]],
                "distances": [[0.08, 0.21]],
            }

    monkeypatch.setattr(store, "get_collection", lambda: FakeCollection())
    monkeypatch.setattr(store, "embed_query", lambda _: [0.1, 0.2, 0.3])

    results = await store.search_docs("rotate deploy key", k=3)

    assert results
    assert results[0]["chunk_id"]
    assert 0 <= results[0]["score"] <= 1