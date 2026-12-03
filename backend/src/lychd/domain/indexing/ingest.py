"""Index files: parse → chunk → embed → store. Unchanged files are skipped."""

from __future__ import annotations

import asyncio
from dataclasses import asdict, dataclass, field
from pathlib import Path

import asyncpg
import httpx

from lychd.domain.indexing.chunk import chunk_sections
from lychd.domain.indexing.parse import PARSER_VERSION, kind_of, parse
from lychd.domain.models import llm
from lychd.domain.models.catalog import EMBED_MODEL_ID
from lychd.system.services.download import sha256_file


@dataclass
class FileResult:
    path: str
    file_name: str
    status: str  # "indexed" | "unchanged" | "error"
    chunks: int = 0
    page_count: int | None = None
    skipped_pages: list[int] = field(default_factory=list)
    error: str | None = None

    def to_json(self) -> dict:
        return asdict(self)


def _is_hidden_or_temp(p: Path) -> bool:
    # hidden files/folders, and Word's "~$name.docx" lock files
    return any(part.startswith(".") for part in p.parts) or p.name.startswith("~$")


def discover(paths: list[Path]) -> list[Path]:
    """Supported files in the given files and folders (folders are searched recursively)."""
    found: set[Path] = set()
    for p in paths:
        p = p.expanduser().resolve()
        if p.is_file() and kind_of(p):
            found.add(p)
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and kind_of(f) and not _is_hidden_or_temp(f.relative_to(p)):
                    found.add(f)
    return sorted(found)


_UPSERT_DOC = """
INSERT INTO documents (path, file_name, kind, sha256, page_count, skipped_pages, parser_version, embed_model)
VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
ON CONFLICT (path) DO UPDATE SET
    file_name = EXCLUDED.file_name, kind = EXCLUDED.kind, sha256 = EXCLUDED.sha256,
    page_count = EXCLUDED.page_count, skipped_pages = EXCLUDED.skipped_pages,
    parser_version = EXCLUDED.parser_version, embed_model = EXCLUDED.embed_model,
    ingested_at = now()
RETURNING id
"""


async def ingest_file(pool: asyncpg.Pool, http: httpx.AsyncClient, path: Path) -> FileResult:
    result = FileResult(path=str(path), file_name=path.name, status="indexed")
    try:
        sha = await asyncio.to_thread(sha256_file, path)
        row = await pool.fetchrow(
            "SELECT sha256, parser_version, embed_model, page_count, skipped_pages,"
            " (SELECT count(*) FROM chunks WHERE document_id = documents.id) AS n"
            " FROM documents WHERE path = $1",
            str(path),
        )
        if row and (row["sha256"], row["parser_version"], row["embed_model"]) == (sha, PARSER_VERSION, EMBED_MODEL_ID):
            result.status = "unchanged"
            result.chunks, result.page_count, result.skipped_pages = row["n"], row["page_count"], list(row["skipped_pages"])
            return result

        parsed = await asyncio.to_thread(parse, path)
        chunks = chunk_sections(parsed.sections)
        vectors = await llm.embed(http, [c.text for c in chunks]) if chunks else []

        # Embed first, then swap the document's chunks in one transaction: a failure
        # anywhere above leaves the previously indexed version intact.
        async with pool.acquire() as conn, conn.transaction():
            doc_id = await conn.fetchval(
                _UPSERT_DOC, str(path), path.name, parsed.kind, sha, parsed.page_count,
                parsed.skipped_pages, PARSER_VERSION, EMBED_MODEL_ID,
            )  # fmt: skip
            await conn.execute("DELETE FROM chunks WHERE document_id = $1", doc_id)
            await conn.executemany(
                "INSERT INTO chunks (document_id, ord, page, locator, text, embedding) VALUES ($1, $2, $3, $4, $5, $6)",
                [(doc_id, i, c.page, c.locator, c.text, v) for i, (c, v) in enumerate(zip(chunks, vectors))],
            )
        result.chunks, result.page_count, result.skipped_pages = len(chunks), parsed.page_count, parsed.skipped_pages
    except Exception as e:  # report per file; one bad file shouldn't stop the rest
        result.status, result.error = "error", f"{type(e).__name__}: {e}"
    return result


async def remove_missing(pool: asyncpg.Pool, under: list[Path]) -> int:
    """Forget indexed documents under these folders whose files no longer exist."""
    removed = 0
    for folder in (p.expanduser().resolve() for p in under):
        if not folder.is_dir():
            continue
        prefix = str(folder).rstrip("/\\") + ("\\" if "\\" in str(folder) else "/")
        rows = await pool.fetch("SELECT id, path FROM documents WHERE starts_with(path, $1)", prefix)
        gone = [r["id"] for r in rows if not Path(r["path"]).exists()]
        if gone:
            await pool.execute("DELETE FROM documents WHERE id = ANY($1::bigint[])", gone)
            removed += len(gone)
    return removed
