# Ingestion Loaders

This document describes the available data loaders for the RAG pipeline.

## DOCX

The DOCX loader extracts text from `.docx` files.

### Usage

To use the loader, import the `load_docx` function from `scripts.ingestion.docx_loader` and pass the path to your `.docx` file.

```python
from scripts.ingestion.docx_loader import load_docx

path_to_docx = "path/to/your/document.docx"
text, metadata = load_docx(path_to_docx)

print("Extracted text:", text)
print("Metadata:", metadata)
```

The `load_docx` function returns a tuple where the first element is the extracted plain text as a string, and the second element is a metadata dictionary. The metadata dictionary will always contain the keys `source` and `content_type`.