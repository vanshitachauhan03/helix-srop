from __future__ import annotations

from typing import Sequence

import google.generativeai as genai

from app.core.config import settings


def configure_google() -> None:
    if settings.google_api_key:
        genai.configure(api_key=settings.google_api_key)


def embed_texts(texts: Sequence[str]) -> list[list[float]]:
    configure_google()
    vectors: list[list[float]] = []
    for text in texts:
        result = genai.embed_content(
            model=settings.embedding_model,
            content=text,
            task_type="retrieval_document",
        )
        vectors.append(result["embedding"])
    return vectors


def embed_query(text: str) -> list[float]:
    configure_google()
    result = genai.embed_content(
        model=settings.embedding_model,
        content=text,
        task_type="retrieval_query",
    )
    return result["embedding"]