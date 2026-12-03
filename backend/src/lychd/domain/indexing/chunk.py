"""Turn parsed sections into chunks for embedding.

- A PDF page is one chunk, so every answer can cite an exact page. Slides are short;
  merging pages would blur citations.
- Very long sections are split into overlapping windows that keep their page/locator.
- Consecutive Word paragraphs under the same heading are merged up to TARGET characters.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from lychd.domain.indexing.parse import Section

TARGET = 1000  # aim for chunks of about this many characters
SPLIT_ABOVE = 1500  # split a single section only when it is longer than this
OVERLAP = 150


@dataclass(frozen=True)
class Chunk:
    page: int | None
    locator: str
    text: str


def split_windows(text: str, size: int = TARGET, overlap: int = OVERLAP) -> list[str]:
    """Split text into ~size-character windows, breaking at line or sentence ends."""
    if len(text) <= size:
        return [text]
    windows = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            # prefer to break at a newline, then a sentence end, then a space, in the last 30%
            floor = start + int(size * 0.7)
            for sep in ("\n", ". ", " "):
                cut = text.rfind(sep, floor, end)
                if cut != -1:
                    end = cut + len(sep)
                    break
        windows.append(text[start:end].strip())
        if end >= len(text):
            break
        next_start = max(end - overlap, start + 1)
        space = text.find(" ", next_start, end)  # begin the overlap on a word boundary
        start = space + 1 if space != -1 else next_start
    return [w for w in windows if w]


def chunk_sections(sections: Iterable[Section]) -> list[Chunk]:
    chunks: list[Chunk] = []
    buf: list[str] = []
    buf_page: int | None = None
    buf_locator = ""

    def flush() -> None:
        nonlocal buf
        if buf:
            chunks.append(Chunk(buf_page, buf_locator, "\n".join(buf)))
            buf = []

    for s in sections:
        if len(s.text) > SPLIT_ABOVE:
            flush()
            chunks.extend(Chunk(s.page, s.locator, w) for w in split_windows(s.text))
            continue
        same_place = s.locator == buf_locator and s.page == buf_page
        if buf and (not same_place or sum(len(t) + 1 for t in buf) + len(s.text) > TARGET):
            flush()
        if not buf:
            buf_page, buf_locator = s.page, s.locator
        buf.append(s.text)
    flush()
    return chunks
