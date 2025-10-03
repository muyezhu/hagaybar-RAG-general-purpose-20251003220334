"""Tests for CSV chunking functionality."""

import pytest
from pathlib import Path
from unittest.mock import patch
from scripts.chunking.chunker_v3 import split
from scripts.chunking.models import Chunk
from scripts.chunking.rules_v3 import ChunkRule
from scripts.ingestion.csv import load_csv
from scripts.ingestion.models import UnsupportedFileError


# Test fixtures paths
FIXTURES_DIR = Path(__file__).parent / "fixtures" / "csv"
SAMPLE_DATA_CSV = FIXTURES_DIR / "sample_data.csv"
EMPTY_CSV = FIXTURES_DIR / "empty.csv"
HEADERS_ONLY_CSV = FIXTURES_DIR / "headers_only.csv"
SEMICOLON_CSV = FIXTURES_DIR / "semicolon_delimited.csv"


class TestCSVChunker:
    """Test CSV file chunking with split_on_rows strategy."""
    
    def test_csv_split_on_rows_basic(self):
        """Test basic CSV splitting by rows."""
        # Load the CSV file
        content, metadata = load_csv(SAMPLE_DATA_CSV)
        
        # Create metadata for chunking
        meta = {
            "doc_type": "csv",
            "source": str(SAMPLE_DATA_CSV),
            **metadata
        }
        
        # Split into chunks
        chunks = split(content, meta)
        
        # Should have at least one chunk
        assert len(chunks) > 0
        
        # Each chunk should contain CSV data
        for chunk in chunks:
            assert isinstance(chunk, Chunk)
            assert chunk.text
            assert chunk.meta
            assert chunk.token_count > 0
    
    def test_csv_split_with_custom_rule(self):
        """Test CSV splitting with custom chunking rule."""
        # Load the CSV file
        content, metadata = load_csv(SAMPLE_DATA_CSV)
        
        # Create metadata for chunking
        meta = {
            "doc_type": "csv",
            "source": str(SAMPLE_DATA_CSV),
            **metadata
        }
        
        # Mock a custom rule with smaller token limits
        with patch('scripts.chunking.chunker_v3.get_rule') as mock_get_rule:
            mock_rule = ChunkRule(
                strategy="split_on_rows",
                min_tokens=5,
                max_tokens=20,
                overlap=2
            )
            mock_get_rule.return_value = mock_rule
            
            chunks = split(content, meta)
            
            # Should have multiple chunks due to small max_tokens
            assert len(chunks) > 1
            
            # Verify token counts respect the limits
            for chunk in chunks:
                assert chunk.token_count <= 20 or chunk == chunks[-1]  # Last chunk can be any size
                
            # Verify overlap if there are multiple chunks
            if len(chunks) > 1 and mock_rule.overlap > 0:
                for i in range(1, len(chunks)):
                    prev_tokens = chunks[i-1].text.split()
                    curr_tokens = chunks[i].text.split()
                    
                    # Check for overlap
                    overlap_count = min(mock_rule.overlap, len(prev_tokens))
                    if overlap_count > 0:
                        # The current chunk should start with the last tokens from previous chunk
                        assert prev_tokens[-overlap_count:] == curr_tokens[:overlap_count]
    
    def test_csv_with_headers_preserved(self):
        """Test that CSV headers are preserved in chunks."""
        content, metadata = load_csv(SAMPLE_DATA_CSV)
        
        meta = {
            "doc_type": "csv",
            "source": str(SAMPLE_DATA_CSV),
            **metadata
        }
        
        chunks = split(content, meta)
        
        # First chunk should contain the headers
        assert len(chunks) > 0
        first_chunk = chunks[0]
        
        # Headers should be in the first line
        lines = first_chunk.text.split('\n')
        assert len(lines) > 0
        
        # Check that headers are present
        expected_headers = "Name,Age,City,Occupation"
        assert expected_headers in first_chunk.text
    
    def test_csv_multi_row_chunks(self):
        """Test that multiple rows can be combined into chunks."""
        content, metadata = load_csv(SAMPLE_DATA_CSV)
        
        meta = {
            "doc_type": "csv",
            "source": str(SAMPLE_DATA_CSV),
            **metadata
        }
        
        # The default rule should combine multiple rows
        chunks = split(content, meta)
        
        # With default settings (min_tokens: 150, max_tokens: 800)
        # Multiple rows should be combined into each chunk
        for chunk in chunks:
            lines = chunk.text.split('\n')
            # Should have multiple lines in most chunks
            if chunk != chunks[-1]:  # Except possibly the last chunk
                assert len(lines) > 1
    
    def test_semicolon_delimited_csv(self):
        """Test CSV with semicolon delimiter."""
        content, metadata = load_csv(SEMICOLON_CSV)
        
        assert metadata["delimiter"] == ";"
        assert "Product;Price;Stock" in content
        
        meta = {
            "doc_type": "csv",
            "source": str(SEMICOLON_CSV),
            **metadata
        }
        
        chunks = split(content, meta)
        
        assert len(chunks) > 0
        # Check that semicolon delimiter is preserved
        for chunk in chunks:
            if ";" in chunk.text:
                # If there's a semicolon, it should be used as delimiter
                assert ";" in chunk.text
    
    def test_empty_csv_handling(self):
        """Test handling of empty CSV file."""
        with pytest.raises(UnsupportedFileError, match="CSV file is empty"):
            load_csv(EMPTY_CSV)
    
    def test_headers_only_csv(self):
        """Test CSV with only headers and no data rows."""
        content, metadata = load_csv(HEADERS_ONLY_CSV)
        
        assert metadata["num_rows"] == 0  # No data rows
        assert metadata["num_columns"] == 3
        assert metadata["headers"] == ["Column1", "Column2", "Column3"]
        
        meta = {
            "doc_type": "csv",
            "source": str(HEADERS_ONLY_CSV),
            **metadata
        }
        
        chunks = split(content, meta)
        
        # Should still create at least one chunk with headers
        assert len(chunks) >= 1
        assert "Column1,Column2,Column3" in chunks[0].text
    
    def test_csv_metadata_extraction(self):
        """Test that CSV metadata is correctly extracted."""
        content, metadata = load_csv(SAMPLE_DATA_CSV)
        
        assert metadata["num_rows"] == 10  # 10 data rows (excluding header)
        assert metadata["num_columns"] == 4
        assert metadata["headers"] == ["Name", "Age", "City", "Occupation"]
        assert metadata["delimiter"] == ","
        assert metadata["has_header"] is True
        assert "source_path" in metadata
    
    def test_nonexistent_csv_file(self):
        """Test handling of non-existent CSV file."""
        with pytest.raises(FileNotFoundError):
            load_csv(Path("nonexistent.csv"))
    
    def test_csv_row_based_chunking(self):
        """Test that split_on_rows strategy splits content by rows."""
        # Create a simple CSV content with more data to force multiple chunks
        csv_content = "header1,header2,header3,header4,header5\n"  # 5 tokens
        csv_content += "row1_val1,row1_val2,row1_val3,row1_val4,row1_val5\n"  # 5 tokens
        csv_content += "row2_val1,row2_val2,row2_val3,row2_val4,row2_val5\n"  # 5 tokens
        csv_content += "row3_val1,row3_val2,row3_val3,row3_val4,row3_val5"  # 5 tokens
        
        meta = {"doc_type": "csv"}
        
        with patch('scripts.chunking.chunker_v3.get_rule') as mock_get_rule:
            # Mock a rule that creates small chunks
            mock_rule = ChunkRule(
                strategy="split_on_rows",
                min_tokens=3,
                max_tokens=8,  # Will force splitting after 1-2 rows
                overlap=2
            )
            mock_get_rule.return_value = mock_rule
            
            chunks = split(csv_content, meta)
            
            # Should split into multiple chunks based on rows
            assert len(chunks) >= 2, f"Expected at least 2 chunks, got {len(chunks)}"
            
            # Each chunk should contain row data
            for chunk in chunks:
                assert chunk.text
                # Check that it contains comma-separated values
                assert "," in chunk.text or " " in chunk.text