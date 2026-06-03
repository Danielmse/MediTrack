# Copyright 2026 Daniel Maturana — see LICENSE for terms.
"""Client for the self-hosted embedding service (Qwen3-Embedding-0.6B via TEI on GPU).

Internal use only: the document ingest embeds each product's composed text, and the `/search`
endpoint embeds the incoming query. Qwen3 retrieval is asymmetric — the query carries a short
retrieval instruction, the product text is embedded raw. The service speaks the OpenAI embeddings
API, so this client is portable to TEI/vLLM unchanged.
"""

from __future__ import annotations

import httpx

from ..config import settings

# Qwen3-Embedding's retrieval instruction for queries; products are embedded as raw text.
QUERY_PROMPT = (
    "Instruct: Given a search query, retrieve medications whose information matches it\nQuery: "
)


async def embed(texts: list[str], *, is_query: bool = False) -> list[list[float]]:
    """Embed `texts` via the embedding service, returning one 1024-dim vector each.

    Queries are prefixed with Qwen3's retrieval instruction; product text is sent raw.
    """
    inputs = [QUERY_PROMPT + t for t in texts] if is_query else texts
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{settings.embedding_url}/v1/embeddings",
            json={"model": settings.embedding_model, "input": inputs},
        )
        resp.raise_for_status()
        data = resp.json()["data"]
        return [item["embedding"] for item in sorted(data, key=lambda d: d["index"])]
