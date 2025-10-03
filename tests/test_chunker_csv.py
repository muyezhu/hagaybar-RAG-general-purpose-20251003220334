import pytest

from scripts.chunking.chunker_v2 import BaseChunker, Chunk
from scripts.ingestion.csv import load_csv


pytestmark = pytest.mark.legacy_chunker


class DummyRule:
    def __init__(self, split_strategy: str):
        self.split_strategy = split_strategy


@pytest.fixture()
def csv_fixture(tmp_path):
    csv_text = (
        "Name,Age,City\n"
        "Alice,30,Paris\n"
        "Bob,25,Berlin\n"
        "Charlie,35,London\n"
    )
    csv_path = tmp_path / "people.csv"
    csv_path.write_text(csv_text, encoding="utf-8")
    return csv_path


def test_load_csv_returns_serialised_text_and_metadata(csv_fixture):
    text, metadata = load_csv(csv_fixture)

    assert metadata["content_type"] == "csv"
    assert metadata["num_rows"] == 4
    assert metadata["header"] == ["Name", "Age", "City"]
    assert text.splitlines()[0] == "Name,Age,City"
    assert text.splitlines()[-1] == "Charlie,35,London"


def test_split_on_rows_creates_one_chunk_per_row(monkeypatch, csv_fixture):
    text, metadata = load_csv(csv_fixture)
    chunker = BaseChunker()

    def _fake_get_rule(doc_type: str):
        assert doc_type == "csv"
        return DummyRule("split_on_rows")

    monkeypatch.setattr(
        "scripts.chunking.chunker_v2.get_rule",
        _fake_get_rule,
    )

    doc_meta = {"doc_type": "csv", **metadata}
    chunks = chunker.split("csv-doc-1", text, doc_meta)

    assert len(chunks) == metadata["num_rows"]
    assert all(isinstance(chunk, Chunk) for chunk in chunks)

    first_chunk = chunks[0]
    assert first_chunk.text == "Name,Age,City"
    assert first_chunk.meta["row_number"] == 1
    assert first_chunk.meta["doc_type"] == "csv"

    last_chunk = chunks[-1]
    assert last_chunk.text == "Charlie,35,London"
    assert last_chunk.meta["row_number"] == metadata["num_rows"]
    assert last_chunk.meta["doc_type"] == "csv"

    for index, chunk in enumerate(chunks, start=1):
        assert chunk.meta["split_strategy"] == "split_on_rows"
        assert chunk.doc_id == "csv-doc-1"
