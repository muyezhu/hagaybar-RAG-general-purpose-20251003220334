import re
from pathlib import Path
from docx import Document


def load_docx(path: str | Path) -> tuple[str, dict]:
    """
    Load a DOCX file and return its plain-text content plus basic metadata.
    
    Args:
        path: Path to the DOCX file
        
    Returns:
        Tuple of (text, metadata) where metadata = {"source": str(path), "content_type": "docx"}
        
    Text extraction rules:
    - Include all paragraph text in document order
    - Include text inside tables (row-major order)
    - Ignore images, comments, footnotes, endnotes
    - Collapse consecutive whitespace to a single space; trim leading/trailing space
    """
    path = Path(path)
    
    # Load the document
    doc = Document(path)
    
    text_parts = []
    
    # Extract text from paragraphs
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            text_parts.append(paragraph.text.strip())
    
    # Extract text from tables (row-major order)
    for table in doc.tables:
        for row in table.rows:
            row_text = []
            for cell in row.cells:
                if cell.text.strip():
                    row_text.append(cell.text.strip())
            if row_text:
                text_parts.append(" ".join(row_text))
    
    # Join all text parts and clean up whitespace
    full_text = " ".join(text_parts)
    
    # Collapse consecutive whitespace to a single space and trim
    cleaned_text = re.sub(r'\s+', ' ', full_text).strip()
    
    return cleaned_text, {"source": str(path), "content_type": "docx"}