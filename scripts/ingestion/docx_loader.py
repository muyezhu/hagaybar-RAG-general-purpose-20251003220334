import pathlib
import re
from typing import Tuple, Dict, Union

import docx

def load_docx(path: Union[str, pathlib.Path]) -> Tuple[str, Dict[str, str]]:
    """
    Ingests a single .docx file and returns its plain-text content plus basic metadata.

    Args:
        path: The path to the .docx file.

    Returns:
        A tuple containing the extracted text and a metadata dictionary.
    """
    try:
        document = docx.Document(path)
    except (docx.opc.exceptions.PackageNotFoundError, ValueError, FileNotFoundError):
        # Handle cases where the file is not found or is not a valid docx
        return "", {"source": str(path), "content_type": "docx"}
        
    text_parts = []

    for para in document.paragraphs:
        if para.text:
            text_parts.append(para.text)

    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text:
                    text_parts.append(cell.text)

    full_text = " ".join(text_parts)
    # Collapse consecutive whitespace to a single space and trim.
    clean_text = re.sub(r'\s+', ' ', full_text).strip()

    metadata = {
        "source": str(path),
        "content_type": "docx",
    }

    return clean_text, metadata