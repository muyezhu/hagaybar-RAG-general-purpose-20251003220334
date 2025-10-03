import csv
from pathlib import Path
from scripts.ingestion.models import RawDoc, UnsupportedFileError

def load_csv(path: str | Path) -> RawDoc:
    """
    Load a CSV file, returning its content and metadata.

    Args:
        path: The path to the CSV file.

    Returns:
        A RawDoc tuple containing the file content as a single string and a dictionary of metadata.

    Raises:
        FileNotFoundError: If the file is not found at the specified path.
        UnsupportedFileError: If the file is empty or another processing error occurs.
    """
    if not isinstance(path, Path):
        path = Path(path)

    try:
        with open(path, mode='r', newline='', encoding='utf-8') as csvfile:
            # The entire content is read as a single string.
            # The 'split_on_rows' strategy in the chunker will handle splitting.
            full_text = csvfile.read()

            if not full_text.strip():
                raise UnsupportedFileError(f"CSV file is empty: {path}")

            # Reset cursor to count rows for metadata
            csvfile.seek(0)
            try:
                # Use the csv module to accurately count rows, handling quoted newlines.
                num_rows = sum(1 for _ in csv.reader(csvfile))
            except csv.Error as e:
                raise UnsupportedFileError(f"Failed to parse CSV {path}: {e}")


            metadata = {
                "source_path": str(path.resolve()),
                "num_rows": num_rows,
            }

            return full_text, metadata

    except FileNotFoundError:
        # Propagate this error as it's expected by tests for non-existent files.
        raise
    except Exception as e:
        # Broad catch for other unexpected errors during file processing.
        raise UnsupportedFileError(f"An unexpected error occurred while processing CSV {path}: {e}") from e