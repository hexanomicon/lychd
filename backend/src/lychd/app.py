"""LychD v1 backend API. Run by `lychd start`, which binds it to 127.0.0.1 only."""

from __future__ import annotations

import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path

import httpx
from litestar import Litestar, get, post
from litestar.datastructures import State
from litestar.exceptions import ValidationException
from litestar.response import Stream

from lychd.db import postgres
from lychd.domain.answering import answer, retrieve
from lychd.domain.indexing import ingest
from lychd.domain.models import llm


@asynccontextmanager
async def lifespan(app: Litestar) -> AsyncIterator[None]:
    # Every model call would otherwise be logged at INFO on the launcher's console.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    app.state.pool = await postgres.create_pool()
    app.state.http = httpx.AsyncClient()
    try:
        yield
    finally:
        await app.state.http.aclose()
        await app.state.pool.close()


@dataclass
class IngestRequest:
    paths: list[str]


@dataclass
class QuestionRequest:
    question: str
    top_k: int = retrieve.TOP_K


def _question(data: QuestionRequest) -> str:
    q = data.question.strip()
    if not q:
        raise ValidationException("question must not be empty")
    return q


@get("/api/health")
async def health(state: State) -> dict:
    try:
        db_ok = await state.pool.fetchval("SELECT 1") == 1
    except Exception:
        db_ok = False
    components = {
        "database": db_ok,
        "chat_model": await llm.healthy(state.http, llm.chat_url()),
        "embedding_model": await llm.healthy(state.http, llm.embed_url()),
    }
    body: dict = {"app": "lychd", "status": "ok" if all(components.values()) else "degraded", "components": components}
    if db_ok:
        body["documents"] = await state.pool.fetchval("SELECT count(*) FROM documents")
        body["chunks"] = await state.pool.fetchval("SELECT count(*) FROM chunks")
    return body


@post("/api/ingest")
async def ingest_files(state: State, data: IngestRequest) -> dict:
    """Index files and folders. Paths must be absolute paths on this machine."""
    roots = [Path(p) for p in data.paths]
    files = ingest.discover(roots)
    results = [await ingest.ingest_file(state.pool, state.http, f) for f in files]
    removed = await ingest.remove_missing(state.pool, roots)
    return {"files": [r.to_json() for r in results], "removed_missing": removed}


@post("/api/search")
async def search(state: State, data: QuestionRequest) -> dict:
    sources = await retrieve.retrieve(state.pool, state.http, _question(data), data.top_k)
    return {"sources": [s.to_json() for s in sources]}


@post("/api/ask")
async def ask(state: State, data: QuestionRequest) -> Stream:
    """Stream newline-delimited JSON events: sources, then answer deltas, then done."""
    question = _question(data)

    async def events() -> AsyncIterator[bytes]:
        try:
            async for event in answer.ask(state.pool, state.http, question):
                yield (json.dumps(event) + "\n").encode()
        except Exception as e:
            yield (json.dumps({"type": "error", "message": f"{type(e).__name__}: {e}"}) + "\n").encode()

    return Stream(events(), media_type="application/x-ndjson")


app = Litestar(route_handlers=[health, ingest_files, search, ask], lifespan=[lifespan])
