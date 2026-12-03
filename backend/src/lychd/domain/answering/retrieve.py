"""Find the chunks most relevant to a question: vector search + full-text search,
merged with Reciprocal Rank Fusion (RRF)."""

from __future__ import annotations

from dataclasses import dataclass

import asyncpg
import httpx

from lychd.domain.models import llm
from lychd.domain.models.catalog import EMBED_QUERY_PREFIX

CANDIDATES = 30  # taken from each search before fusing
TOP_K = 8
CHAR_BUDGET = 12_000  # max characters of source text given to the model
RRF_K = 60


@dataclass(frozen=True)
class Source:
    n: int  # 1-based number used in citations: [n]
    chunk_id: int
    file_name: str
    path: str
    page: int | None
    locator: str
    text: str
    score: float

    def label(self) -> str:
        return f"{self.file_name}, {self.locator}"

    def to_json(self) -> dict:
        return {
            "n": self.n,
            "file_name": self.file_name,
            "path": self.path,
            "page": self.page,
            "locator": self.locator,
            "text": self.text,
            "score": round(self.score, 5),
        }


def rrf_fuse(rankings: list[list[int]], k: int = RRF_K) -> list[tuple[int, float]]:
    """Merge ranked id lists: each id scores sum(1 / (k + rank)). Best first."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


_VECTOR_SQL = "SELECT id FROM chunks ORDER BY embedding <=> $1 LIMIT $2"

# Full-text: OR the question's words (requiring all of them rarely matches a question).
# plainto_tsquery already stems the words, so the OR-ed query is parsed with 'simple'.
_FTS_SQL = """
WITH q AS (
    SELECT to_tsquery('simple', replace(plainto_tsquery('english', $1)::text, '&', '|')) AS query
)
SELECT c.id FROM chunks c, q
WHERE q.query::text <> '' AND c.tsv @@ q.query
ORDER BY ts_rank_cd(c.tsv, q.query) DESC
LIMIT $2
"""

_FETCH_SQL = """
SELECT c.id, c.page, c.locator, c.text, d.file_name, d.path
FROM chunks c JOIN documents d ON d.id = c.document_id
WHERE c.id = ANY($1::bigint[])
"""


async def retrieve(pool: asyncpg.Pool, http: httpx.AsyncClient, question: str, top_k: int = TOP_K) -> list[Source]:
    [qvec] = await llm.embed(http, [EMBED_QUERY_PREFIX + question])
    async with pool.acquire() as conn:
        vec_ids = [r["id"] for r in await conn.fetch(_VECTOR_SQL, qvec, CANDIDATES)]
        fts_ids = [r["id"] for r in await conn.fetch(_FTS_SQL, question, CANDIDATES)]
        fused = rrf_fuse([vec_ids, fts_ids])[:top_k]
        rows = {r["id"]: r for r in await conn.fetch(_FETCH_SQL, [i for i, _ in fused])}

    sources: list[Source] = []
    used = 0
    for chunk_id, score in fused:
        row = rows.get(chunk_id)
        if row is None:
            continue
        if sources and used + len(row["text"]) > CHAR_BUDGET:
            break
        used += len(row["text"])
        sources.append(
            Source(
                n=len(sources) + 1,
                chunk_id=chunk_id,
                file_name=row["file_name"],
                path=row["path"],
                page=row["page"],
                locator=row["locator"],
                text=row["text"],
                score=score,
            )
        )
    return sources
