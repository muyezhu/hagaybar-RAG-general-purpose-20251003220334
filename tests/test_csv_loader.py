"""Tests for CSV file loader."""

import pytest
from pathlib import Path
from scripts.ingestion.csv import load_csv
from scripts.ingestion.models import UnsupportedFileError


# Test fixtures paths
FIXTURES_DIR = Path(__file__).parent / "fixtures" / "csv"
SAMPLE_DATA_CSV = FIXTURES_DIR / "sample_data.csv"
EMPTY_CSV = FIXTURES_DIR / "empty.csv"
HEADERS_ONLY_CSV = FIXTURES_DIR / "headers_only.csv"
SEMICOLON_CSV = FIXTURES_DIR / "semicolon_delimited.csv"


class TestCSVLoader:
    """Test CSV file loading functionality."""
    
    def test_load_simple_csv_success(self):
        """Test loading a simple CSV file."""
        content, metadata = load_csv(SAMPLE_DATA_CSV)
        
        # Check content
        assert "Name,Age,City,Occupation" in content
        assert "John Doe,30,New York,Software Engineer" in content
        assert "Jane Smith,25,San Francisco,Data Scientist" in content
        
        # Check metadata
        assert metadata["source_path"] == str(SAMPLE_DATA_CSV.resolve())
        assert metadata["num_rows"] == 10  # 10 data rows
        assert metadata["num_columns"] == 4
        assert metadata["headers"] == ["Name", "Age", "City", "Occupation"]
        assert metadata["delimiter"] == ","
        assert metadata["has_header"] is True
    
    def test_load_semicolon_delimited_csv(self):
        """Test loading CSV with semicolon delimiter."""
        content, metadata = load_csv(SEMICOLON_CSV)
        
        # Check content
        assert "Product;Price;Stock" in content
        assert "Laptop;999.99;15" in content
        assert "Mouse;29.99;50" in content
        
        # Check metadata
        assert metadata["delimiter"] == ";"
        assert metadata["num_rows"] == 4  # 4 data rows
        assert metadata["num_columns"] == 3
        assert metadata["headers"] == ["Product", "Price", "Stock"]
    
    def test_load_headers_only_csv(self):
        """Test loading CSV with only headers."""
        content, metadata = load_csv(HEADERS_ONLY_CSV)
        
        # Check content
        assert content == "Column1,Column2,Column3"
        
        # Check metadata
        assert metadata["num_rows"] == 0  # No data rows
        assert metadata["num_columns"] == 3
        assert metadata["headers"] == ["Column1", "Column2", "Column3"]
        assert metadata["has_header"] is True
    
    def test_load_empty_csv_raises_error(self):
        """Test that loading empty CSV raises error."""
        with pytest.raises(UnsupportedFileError, match="CSV file is empty"):
            load_csv(EMPTY_CSV)
    
    def test_load_nonexistent_csv_raises_error(self):
        """Test that loading non-existent file raises error."""
        with pytest.raises(FileNotFoundError, match="CSV file not found"):
            load_csv(Path("nonexistent.csv"))
    
    def test_load_csv_with_path_string(self):
        """Test loading CSV with string path."""
        content, metadata = load_csv(str(SAMPLE_DATA_CSV))
        
        assert "Name,Age,City,Occupation" in content
        assert metadata["num_rows"] == 10
    
    def test_csv_with_irregular_rows(self):
        """Test CSV with rows having different column counts."""
        # Create a temporary CSV with irregular rows
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write("Col1,Col2,Col3\n")
            f.write("Val1,Val2\n")  # Missing one column
            f.write("Val3,Val4,Val5,Val6\n")  # Extra column
            temp_path = Path(f.name)
        
        try:
            content, metadata = load_csv(temp_path)
            
            # Should handle irregular rows gracefully
            lines = content.split('\n')
            assert len(lines) == 3
            
            # First row (headers)
            assert lines[0] == "Col1,Col2,Col3"
            
            # Second row should be padded
            assert lines[1] == "Val1,Val2,"
            
            # Third row should be truncated
            assert lines[2] == "Val3,Val4,Val5"
            
        finally:
            temp_path.unlink()  # Clean up
    
    def test_csv_with_unicode(self):
        """Test CSV with Unicode characters."""
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', suffix='.csv', delete=False) as f:
            f.write("Name,City\n")
            f.write("Jos├⌐,S├úo Paulo\n")
            f.write("µ¥ÄµÿÄ,σîùΣ║¼\n")
            temp_path = Path(f.name)
        
        try:
            content, metadata = load_csv(temp_path)
            
            assert "Jos├⌐,S├úo Paulo" in content
            assert "µ¥ÄµÿÄ,σîùΣ║¼" in content
            assert metadata["num_rows"] == 2
            
        finally:
            temp_path.unlink()  # Clean up
    
    def test_csv_with_quotes(self):
        """Test CSV with quoted fields."""
        import tempfile
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write('Name,Description\n')
            f.write('Item1,"This is a, comma-separated, description"\n')
            f.write('Item2,"Quote with ""nested"" quotes"\n')
            temp_path = Path(f.name)
        
        try:
            content, metadata = load_csv(temp_path)
            
            # CSV reader should handle quotes properly
            # The writer will re-quote fields that contain commas or quotes
            assert 'Item1,"This is a, comma-separated, description"' in content
            assert 'Item2,"Quote with ""nested"" quotes"' in content
            assert metadata["num_rows"] == 2
            
        finally:
            temp_path.unlink()  # Clean up