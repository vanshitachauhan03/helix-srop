from __future__ import annotations

from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection

from app.core.config import settings
from app.rag.embeddings import embed_query


def get_chroma_client() -> chromadb.PersistentClient:
    return chromadb.PersistentClient(path=settings.chroma_path)


def get_collection() -> Collection:
    client = get_chroma_client()
    return client.get_or_create_collection(name=settings.chroma_collection)


def upsert_chunks(chunks: list[dict[str, Any]], embeddings: list[list[float]]) -> None:
    collection = get_collection()
    collection.upsert(
        ids=[chunk["chunk_id"] for chunk in chunks],
        documents=[chunk["text"] for chunk in chunks],
        metadatas=[
            {
                "source": chunk["source"],
                "title": chunk["metadata"]["title"],
                "product_area": chunk["metadata"]["product_area"],
                "heading": chunk["metadata"]["heading"],
            }
            for chunk in chunks
        ],
        embeddings=embeddings,
    )


async def search_docs(query: str, k: int = 3) -> list[dict]:
    collection = get_collection()
    query_embedding = embed_query(query)
    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )

    ids = result["ids"][0]
    docs = result["documents"][0]
    metas = result["metadatas"][0]
    distances = result["distances"][0]

    output: list[dict] = []
    for chunk_id, doc, meta, distance in zip(ids, docs, metas, distances, strict=False):
        score = max(0.0, min(1.0, 1.0 - float(distance)))
        output.append(
            {
                "chunk_id": chunk_id,
                "score": score,
                "text": doc,
                "source": meta["source"],
                "metadata": {
                    "title": meta["title"],
                    "product_area": meta["product_area"],
                    "heading": meta["heading"],
                },
            }
        )
    return output