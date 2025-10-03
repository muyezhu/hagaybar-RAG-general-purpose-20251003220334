from pathlib import Path

from scripts.ingestion.docx_loader import load_docx

FIXTURES = Path(__file__).parent / "fixtures" / "docx"


def test_load_docx_returns_text_and_metadata_for_simple_doc():
    path = FIXTURES / "simple.docx"
    text, metadata = load_docx(path)

    assert "Hello from DOCX world." in text
    assert "Second paragraph" in text
    assert metadata == {"source": str(path), "content_type": "docx"}


def test_load_docx_includes_table_cells_in_row_major_order():
    path = FIXTURES / "table.docx"
    text, metadata = load_docx(path)

    assert text.startswith("Report Summary")
    # Expect headers before rows in row-major order
    header_index = text.index("Name")
    alice_index = text.index("Alice")
    bob_index = text.index("Bob")
    assert header_index < alice_index < bob_index
    assert metadata == {"source": str(path), "content_type": "docx"}


def test_load_docx_empty_file_returns_empty_string():
    path = FIXTURES / "empty.docx"
    text, metadata = load_docx(path)

    assert text == ""
    assert metadata == {"source": str(path), "content_type": "docx"}
