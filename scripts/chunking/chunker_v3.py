# scripts/chunking/chunker_v3.py
"""
Chunker v3 – first slice: paragraph strategy.

For this initial step we:
1. Keep the public signature split(text, meta) -> list
2. Implement a *very* simple paragraph splitter: blank-line separates paragraphs
3. Return a plain list[str] so existing tests pass
"""

import re
from typing import Any, Dict, List
from scripts.chunking.models import Chunk
from scripts.chunking.rules_v3 import ChunkRule
from scripts.chunking.rules_v3 import get_rule


PARA_REGEX = re.compile(r"\n\s*\n")  # one or more blank lines



# --- helpers -----------------------------------------------------------------
def _token_count(text: str, is_csv: bool = False) -> int:
    """Very rough token counter; will be replaced by real tokenizer later."""
    if is_csv:
        # For CSV content, count cells as tokens
        # Try to detect if it's comma-separated
        if ',' in text:
            return len(text.split(','))
        # Could be other delimiters
        elif ';' in text:
            return len(text.split(';'))
        elif '\t' in text:
            return len(text.split('\t'))
    # Default: split on whitespace
    return len(text.split())


# --- public API --------------------------------------------------------------

def merge_chunks_with_overlap(paragraphs: list[str], meta: dict, rule: ChunkRule) -> list[Chunk]:
    chunks = []
    buffer = []
    buffer_tokens = 0
    prev_tail_tokens: list[str] = []
    
    # Check if this is CSV data
    is_csv = meta.get("doc_type") == "csv" or rule.strategy == "split_on_rows"

    for para in paragraphs:
        para_tokens = _token_count(para, is_csv=is_csv)
        if buffer_tokens + para_tokens >= rule.max_tokens:
            chunk_tokens = " ".join(prev_tail_tokens + buffer).split()
            chunk_text = " ".join(chunk_tokens)
            actual_token_count = _token_count(chunk_text, is_csv=is_csv)
            if actual_token_count >= rule.min_tokens:
                chunks.append(Chunk(
                    text=chunk_text,
                    meta=meta.copy(),
                    token_count=actual_token_count,
                ))

            prev_tail_tokens = chunk_tokens[-rule.overlap:] if rule.overlap else []
            buffer = []
            buffer_tokens = 0

        buffer.append(para)
        buffer_tokens += para_tokens

    if buffer:
        chunk_tokens = " ".join(prev_tail_tokens + buffer).split()
        chunk_text = " ".join(chunk_tokens)
        actual_token_count = _token_count(chunk_text, is_csv=is_csv)
        chunks.append(Chunk(
            text=chunk_text,
            meta=meta.copy(),
            token_count=actual_token_count,
        ))

    return chunks




def split(text: str, meta: dict) -> list[Chunk]:
    rule = get_rule(meta["doc_type"])

    if rule.strategy in ("by_paragraph", "paragraph"):
        items = [p.strip() for p in PARA_REGEX.split(text.strip()) if p.strip()]
    elif rule.strategy in ("by_slide", "slide"):
        items = [s.strip() for s in text.strip().split("\n---\n") if s.strip()]
    elif rule.strategy in ("blank_line",):
        items = [b.strip() for b in text.strip().split("\n\n") if b.strip()]
    elif rule.strategy == "split_on_rows":
        # For CSV files, each row becomes an item
        # The CSV loader provides content with rows separated by newlines
        items = [row.strip() for row in text.strip().split("\n") if row.strip()]
    elif rule.strategy == "by_email_block":
        # Handle email reply chains - split on common email markers
        # This is a simple implementation that splits on quote markers and "On ... wrote:" patterns
        import re
        
        # Split on email quote markers (>, >>) and "On ... wrote:" patterns
        email_split_pattern = re.compile(r'(?:^|\n)(?:>+\s*|\w+.*wrote:$)', re.MULTILINE)
        
        # Split the text
        parts = email_split_pattern.split(text)
        items = []
        for part in parts:
            # Remove quote markers from the beginning of lines
            cleaned = re.sub(r'^>+\s*', '', part, flags=re.MULTILINE)
            cleaned = cleaned.strip()
            if cleaned:
                items.append(cleaned)
        
        # If no splits were found, treat as a single block
        if not items:
            items = [text.strip()] if text.strip() else []
    else:
        raise ValueError(f"Unsupported strategy: {rule.strategy}")

    return merge_chunks_with_overlap(items, meta, rule)


