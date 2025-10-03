"""CSV ingestion utilities."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Tuple


def _detect_dialect(sample: str) -> csv.Dialect:
    """Return a CSV dialect for the given text sample.

    Falls back to the Excel dialect when sniffing fails or when the sample is
    empty. The detection logic mirrors the behaviour of ``csv.Sniffer`` while
    keeping the call-site tidy.
    """

    default = csv.get_dialect("excel")
    if not sample.strip():
        return default

    try:
        return csv.Sniffer().sniff(sample)
    except csv.Error:
        return default


def _serialise_rows(rows: Iterable[list[str]], delimiter: str) -> str:
    """Serialise parsed CSV rows into a newline-separated string."""

    serialised_rows: list[str] = []
    for row in rows:
        serialised_rows.append(delimiter.join(row))
    return "\n".join(serialised_rows)


def load_csv(path: str | Path) -> Tuple[str, dict]:
    """Load a CSV file and return its textual representation and metadata."""

    path = Path(path)
    with path.open("r", encoding="utf-8", newline="") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        dialect = _detect_dialect(sample)
        reader = csv.reader(handle, dialect)
        rows = list(reader)

    delimiter = getattr(dialect, "delimiter", ",")
    text = _serialise_rows(rows, delimiter)

    metadata = {
        "source": str(path),
        "content_type": "csv",
        "delimiter": delimiter,
        "num_rows": len(rows),
    }

    if rows:
        metadata["header"] = rows[0]

    return text, metadata
