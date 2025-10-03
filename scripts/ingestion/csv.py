"""CSV file loader for ingestion pipeline."""

import csv
from pathlib import Path
from typing import Tuple, Dict, Any
from scripts.ingestion.models import UnsupportedFileError


def load_csv(path: str | Path) -> Tuple[str, Dict[str, Any]]:
    """
    Load and process a CSV file for ingestion.
    
    Args:
        path: Path to the CSV file to load.
        
    Returns:
        A tuple containing:
        - The CSV content as a formatted string (headers + rows)
        - Metadata dictionary with file information
        
    Raises:
        FileNotFoundError: If the file doesn't exist
        UnsupportedFileError: If the file is empty or cannot be read as CSV
    """
    if not isinstance(path, Path):
        path = Path(path)
    
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {path}")
    
    try:
        with path.open('r', encoding='utf-8', newline='') as f:
            # Try to detect the dialect (delimiter, quoting style, etc.)
            sample = f.read(4096)
            f.seek(0)
            
            if not sample.strip():
                raise UnsupportedFileError(f"CSV file is empty: {path}")
            
            try:
                # Try to detect dialect, but provide common delimiters as hints
                dialect = csv.Sniffer().sniff(sample, delimiters=',;\t|')
            except csv.Error:
                # Fall back to default CSV format if detection fails
                dialect = csv.excel()
            
            reader = csv.reader(f, dialect=dialect)
            
            rows = []
            for row in reader:
                rows.append(row)
            
            if not rows:
                raise UnsupportedFileError(f"No data found in CSV: {path}")
            
            # Format the CSV content as a string
            # First row is typically headers
            if len(rows) > 0:
                headers = rows[0]
                # Format as: header1,header2,header3\nrow1_val1,row1_val2,row1_val3\n...
                # Using the detected delimiter
                delimiter = dialect.delimiter
                
                # Build the content string using csv writer for proper formatting
                import io
                output = io.StringIO()
                writer = csv.writer(output, dialect=dialect, lineterminator='\n')
                
                # Write all rows
                for row in rows:
                    # Ensure row has same number of columns as headers (pad with empty if needed)
                    if len(headers) > 0:
                        while len(row) < len(headers):
                            row.append('')
                        # Truncate if row has more columns than headers
                        row = row[:len(headers)]
                    writer.writerow(row)
                
                content = output.getvalue().rstrip('\n')  # Remove trailing newlines
            else:
                content = ''
            
            # Build metadata
            metadata = {
                "source_path": str(path.resolve()),
                "num_rows": len(rows) - 1 if len(rows) > 0 else 0,  # Exclude header row from count
                "num_columns": len(rows[0]) if rows else 0,
                "headers": rows[0] if rows else [],
                "delimiter": dialect.delimiter,
                "has_header": True if len(rows) > 0 else False,
            }
            
            return content, metadata
            
    except UnicodeDecodeError as e:
        raise UnsupportedFileError(f"Cannot decode CSV file {path}: {e}") from e
    except PermissionError as e:
        raise UnsupportedFileError(f"Permission denied reading CSV file {path}: {e}") from e
    except Exception as e:
        # Catch any other unexpected errors
        if isinstance(e, (FileNotFoundError, UnsupportedFileError)):
            raise
        raise UnsupportedFileError(f"Error reading CSV file {path}: {e}") from e