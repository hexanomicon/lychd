"""Clients for the two local llama-servers (OpenAI-compatible API on 127.0.0.1)."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator

import httpx

from lychd.config import settings
from lychd.config.constants import HOST
from lychd.domain.models.catalog import EMBED_DIM

EMBED_BATCH = 32


class ModelError(RuntimeError):
    pass


def chat_url() -> str:
    return f"http://{HOST}:{settings.ports().chat}"


def embed_url() -> str:
    return f"http://{HOST}:{settings.ports().embed}"


async def embed(client: httpx.AsyncClient, texts: list[str]) -> list[list[float]]:
    """Embed texts (in batches). Vectors come back L2-normalised by llama-server."""
    vectors: list[list[float]] = []
    for i in range(0, len(texts), EMBED_BATCH):
        batch = texts[i : i + EMBED_BATCH]
        r = await client.post(
            f"{embed_url()}/v1/embeddings",
            json={"input": batch, "model": "lychd-embed", "encoding_format": "float"},
            timeout=120,
        )
        if r.status_code != 200:
            raise ModelError(f"Embedding server returned HTTP {r.status_code}: {r.text[:300]}")
        data = sorted(r.json()["data"], key=lambda d: d["index"])
        for d in data:
            if len(d["embedding"]) != EMBED_DIM:
                raise ModelError(f"Expected {EMBED_DIM}-dim embeddings, got {len(d['embedding'])}")
            vectors.append(d["embedding"])
    return vectors


async def chat_stream(
    client: httpx.AsyncClient,
    messages: list[dict[str, str]],
    *,
    temperature: float = 0.2,
    max_tokens: int = 1024,
) -> AsyncIterator[str]:
    """Stream the assistant's reply as text deltas."""
    body = {
        "model": "lychd-chat",
        "messages": messages,
        "stream": True,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    async with client.stream("POST", f"{chat_url()}/v1/chat/completions", json=body, timeout=300) as r:
        if r.status_code != 200:
            await r.aread()
            raise ModelError(f"Chat server returned HTTP {r.status_code}: {r.text[:300]}")
        async for line in r.aiter_lines():
            if not line.startswith("data:"):
                continue
            payload = line[5:].strip()
            if payload == "[DONE]":
                break
            choices = json.loads(payload).get("choices") or []
            delta = choices[0].get("delta", {}).get("content") if choices else None
            if delta:
                yield delta


async def healthy(client: httpx.AsyncClient, base_url: str) -> bool:
    try:
        return (await client.get(f"{base_url}/health", timeout=2)).status_code == 200
    except httpx.HTTPError:
        return False
