# Ingestion Loaders

## DOCX

Use `load_docx` to extract text and metadata from Word documents:

```python
from scripts.ingestion.docx_loader import load_docx

text, metadata = load_docx("/path/to/document.docx")
```

The function returns plain text that combines paragraph and table content, along with metadata:

```python
{
    "source": "/path/to/document.docx",
    "content_type": "docx",
}
```

Whitespace within the extracted content is normalised to single spaces.
This keeps downstream chunking consistent across document types.
