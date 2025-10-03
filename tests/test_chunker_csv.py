import pytest
from scripts.chunking.chunker_v3 import split
from scripts.chunking.models import Chunk

# Using a smaller token count for easier testing
MAX_TOKENS = 100
MIN_TOKENS = 30
OVERLAP = 10

@pytest.fixture
def csv_text():
    """A multi-row CSV fixture with predictable token counts."""
    header = "header1 header2 header3" # 3 tokens
    # Each row has 10 words (tokens)
    row = " ".join([f"cell{i}" for i in range(10)]) # 10 tokens
    rows = [header] + [row] * 9 # Header + 9 rows = 10 lines
    return "\n".join(rows)

@pytest.fixture
def csv_rule_override(monkeypatch):
    """Override the default chunk rule for CSV for consistent testing."""
    from scripts.chunking import rules_v3
    
    def mock_get_rule(doc_type):
        if doc_type == 'csv':
            return rules_v3.ChunkRule(
                strategy='split_on_rows',
                max_tokens=MAX_TOKENS,
                min_tokens=MIN_TOKENS,
                overlap=OVERLAP
            )
        return rules_v3.get_rule(doc_type)

    monkeypatch.setattr("scripts.chunking.chunker_v3.get_rule", mock_get_rule)

def test_split_csv_produces_one_chunk(csv_text, csv_rule_override):
    """Verify that the CSV text is split into a single chunk."""
    chunks = split(csv_text, {"doc_type": "csv"})
    assert len(chunks) == 1
    assert isinstance(chunks[0], Chunk)

def test_csv_chunk_content_and_token_count(csv_text, csv_rule_override):
    """Verify the content and token count of the created chunk."""
    chunks = split(csv_text, {"doc_type": "csv"})
    
    lines = csv_text.splitlines()
    expected_text = " ".join(lines)
    
    assert " ".join(chunks[0].text.split()) == " ".join(expected_text.split())
    assert chunks[0].token_count == 3 + 9 * 10 # 93 tokens

def test_split_csv_multiple_chunks(csv_text, monkeypatch):
    """Test that a larger CSV is split into multiple chunks."""
    from scripts.chunking import rules_v3

    def mock_get_rule(doc_type):
        if doc_type == 'csv':
            return rules_v3.ChunkRule(
                strategy='split_on_rows',
                max_tokens=40, # smaller max_tokens to force multiple chunks
                min_tokens=10,
                overlap=5
            )
        return rules_v3.get_rule(doc_type)

    monkeypatch.setattr("scripts.chunking.chunker_v3.get_rule", mock_get_rule)

    chunks = split(csv_text, {"doc_type": "csv"})
    
    assert len(chunks) == 3
    assert chunks[0].token_count == 33
    assert chunks[1].token_count == 35 # 5 overlap + 3*10 from buffer
    assert chunks[2].token_count == 35 # 5 overlap + 3*10 from buffer

    # Verify overlap content
    chunk1_tokens = chunks[0].text.split()
    chunk2_tokens = chunks[1].text.split()
    overlap_tokens = chunk1_tokens[-5:]
    assert chunk2_tokens[:5] == overlap_tokens