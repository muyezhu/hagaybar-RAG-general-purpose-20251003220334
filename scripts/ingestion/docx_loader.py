"""Utilities for loading DOCX files into plain text."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable, Iterator

from docx import Document
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table, _Cell
from docx.text.paragraph import Paragraph

_WHITESPACE_RE = re.compile(r"\s+")

BlockItem = Paragraph | Table
Parent = DocxDocument | _Cell


def load_docx(path: str | Path) -> tuple[str, dict]:
    """Return the plain text and metadata for a DOCX file."""
    path = Path(path)
    document = Document(path)

    pieces: list[str] = []
    for block in _iter_block_items(document):
        pieces.extend(_collect_block_text(block))

    raw_text = " ".join(piece for piece in pieces if piece)
    text = _WHITESPACE_RE.sub(" ", raw_text).strip()

    metadata = {"source": str(path), "content_type": "docx"}
    return text, metadata


def _iter_block_items(parent: Parent) -> Iterator[BlockItem]:
    """Yield paragraphs and tables in document order for *parent*."""
    if isinstance(parent, DocxDocument):
        parent_element = parent.element.body
    else:  # _Cell
        parent_element = parent._tc

    for child in parent_element.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, parent)
        elif isinstance(child, CT_Tbl):
            yield Table(child, parent)


def _collect_block_text(block: BlockItem) -> Iterable[str]:
    """Return textual content for a block element."""
    if isinstance(block, Paragraph):
        text = block.text.strip()
        return [text] if text else []

    # Table
    collected: list[str] = []
    for row in block.rows:
        for cell in row.cells:
            cell_text = _collect_cell_text(cell)
            if cell_text:
                collected.append(cell_text)
    return collected


def _collect_cell_text(cell: _Cell) -> str:
    """Return collapsed text for a table cell."""
    parts: list[str] = []
    for cell_block in _iter_block_items(cell):
        parts.extend(_collect_block_text(cell_block))
    if not parts:
        raw = cell.text.strip()
        return raw
    raw = " ".join(part for part in parts if part)
    return _WHITESPACE_RE.sub(" ", raw).strip()
