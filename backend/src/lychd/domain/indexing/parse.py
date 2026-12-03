"""Extract text from PDF and Word (.docx) files, keeping where each piece came from."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

PARSER_VERSION = "1"
SUPPORTED = {".pdf": "pdf", ".docx": "docx"}
MIN_PAGE_CHARS = 20  # pages with fewer non-space characters are treated as image-only


@dataclass(frozen=True)
class Section:
    """A piece of text and where it came from."""

    page: int | None  # 1-based PDF page; None for Word files
    locator: str  # shown to the user: 'p. 3' or 'section "Budget"'
    text: str


@dataclass
class ParsedDoc:
    kind: str
    sections: list[Section]
    page_count: int | None = None
    skipped_pages: list[int] = field(default_factory=list)


def kind_of(path: Path) -> str | None:
    return SUPPORTED.get(path.suffix.lower())


def parse(path: Path) -> ParsedDoc:
    kind = kind_of(path)
    if kind == "pdf":
        return parse_pdf(path)
    if kind == "docx":
        return parse_docx(path)
    raise ValueError(f"Unsupported file type: {path.name}")


def normalize(text: str) -> str:
    """Tidy extracted text: unify line breaks, collapse runs of spaces, drop blank lines."""
    text = text.replace("\x00", "").replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("￾", "").replace("\x02", "")  # PDFium soft-hyphen markers
    lines = (re.sub(r"[ \t\f\v ]+", " ", line).strip() for line in text.split("\n"))
    return "\n".join(line for line in lines if line)


def _visible_chars(text: str) -> int:
    return len(re.sub(r"\s", "", text))


def parse_pdf(path: Path) -> ParsedDoc:
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(path)
    try:
        sections, skipped = [], []
        for i in range(len(pdf)):
            page = pdf[i]
            textpage = page.get_textpage()
            try:
                text = normalize(textpage.get_text_range())
            finally:
                textpage.close()
                page.close()
            if _visible_chars(text) < MIN_PAGE_CHARS:
                skipped.append(i + 1)
            else:
                sections.append(Section(page=i + 1, locator=f"p. {i + 1}", text=text))
        return ParsedDoc(kind="pdf", sections=sections, page_count=len(pdf), skipped_pages=skipped)
    finally:
        pdf.close()


def _is_heading(paragraph) -> bool:
    style = (paragraph.style.name if paragraph.style is not None else "") or ""
    return style.lower().startswith("heading") or style.lower() == "title"


def parse_docx(path: Path) -> ParsedDoc:
    """Word files have no fixed pages, so text is located by its nearest heading."""
    import docx
    from docx.table import Table
    from docx.text.paragraph import Paragraph

    document = docx.Document(str(path))
    heading: str | None = None
    sections: list[Section] = []

    def add(text: str) -> None:
        text = normalize(text)
        if text:
            locator = f'section "{heading}"' if heading else "start of document"
            sections.append(Section(page=None, locator=locator, text=text))

    for item in document.iter_inner_content():
        if isinstance(item, Paragraph):
            if _is_heading(item) and item.text.strip():
                heading = normalize(item.text)[:80]
            add(item.text)
        elif isinstance(item, Table):
            for row in item.rows:
                cells: list[str] = []
                for cell in row.cells:  # merged cells repeat; keep each once
                    t = normalize(cell.text).replace("\n", " ")
                    if t and (not cells or cells[-1] != t):
                        cells.append(t)
                add(" | ".join(cells))
    return ParsedDoc(kind="docx", sections=sections)
