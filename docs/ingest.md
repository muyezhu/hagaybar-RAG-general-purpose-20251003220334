# Data Ingestion

This document describes the available data loaders for ingesting different file types into the RAG pipeline.

## Overview

Each loader is a Python module in `scripts/ingestion/` that provides a standardized interface for extracting text content and metadata from various file formats. All loaders follow the same pattern:

```python
def load_<type>(path: str | Path) -> tuple[str, dict]:
    """
    Load a file and return (text_content, metadata)
    
    Returns:
        Tuple of (text, metadata) where metadata contains at least:
        - "source": str(path) - the original file path
        - "content_type": str - the file type identifier
    """
```

## Available Loaders

### Email (.eml files)

**Module:** `scripts.ingestion.email_loader`

**Function:** `load_eml(path: str | Path) -> tuple[str, dict]`

**Usage:**
```python
from scripts.ingestion.email_loader import load_eml

text, metadata = load_eml("path/to/email.eml")
print(text)  # Email body content
print(metadata)  # {"source": "path/to/email.eml", "content_type": "email"}
```

**Features:**
- Extracts text from email body (prefers text/plain)
- Handles multipart emails
- Returns email-specific metadata

### DOCX

**Module:** `scripts.ingestion.docx_loader`

**Function:** `load_docx(path: str | Path) -> tuple[str, dict]`

**Usage:**
```python
from scripts.ingestion.docx_loader import load_docx

text, metadata = load_docx("path/to/document.docx")
print(text)  # Document content
print(metadata)  # {"source": "path/to/document.docx", "content_type": "docx"}
```

**Features:**
- Extracts text from all paragraphs in document order
- Includes text from tables (row-major order)
- Ignores images, comments, footnotes, endnotes
- Collapses consecutive whitespace to single spaces
- Trims leading/trailing whitespace

**Text Extraction Rules:**
1. All paragraph text is included in document order
2. Table content is extracted row by row, cell by cell
3. Images, comments, footnotes, and endnotes are ignored
4. Consecutive whitespace is collapsed to single spaces
5. Leading and trailing whitespace is trimmed

**Dependencies:**
- `python-docx>=1.0.0`

## Testing

Each loader includes comprehensive unit tests in the `tests/` directory. Run tests with:

```bash
pytest tests/test_<loader_name>.py -v
```

For coverage reporting:

```bash
pytest tests/test_<loader_name>.py --cov=scripts.ingestion.<loader_name> --cov-report=term-missing
```

## Adding New Loaders

To add a new file type loader:

1. Create a new module in `scripts/ingestion/`
2. Implement the `load_<type>(path) -> tuple[str, dict]` function
3. Add the required dependency to `pyproject.toml`
4. Create comprehensive unit tests
5. Update this documentation

The loader should follow the established patterns for error handling, metadata structure, and text extraction rules.