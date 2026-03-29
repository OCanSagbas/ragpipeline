import pandas as pd
import io

def parse_structured_file(file_bytes: bytes, filename: str, rows_per_chunk: int = 5):
    """
    Parses CSV and Excel files. Groups multiple rows into a single text chunk
    preserving the 'Column: Value | Col2: Val2' structure.
    """
    if filename.endswith(".csv"):
        df = pd.read_csv(io.BytesIO(file_bytes))
    elif filename.endswith(".xlsx"):
        df = pd.read_excel(io.BytesIO(file_bytes))
    else:
        raise ValueError("Unsupported structured file format")

    df = df.fillna("")
    columns = df.columns.tolist()

    chunks = []
    current_chunk_rows = []
    chunk_index = 0

    for idx, row in df.iterrows():
        # Keep non-empty columns only
        row_str = " | ".join(f"{col}: {row[col]}" for col in columns if str(row[col]).strip() != "")
        current_chunk_rows.append(row_str)

        if len(current_chunk_rows) >= rows_per_chunk:
            chunk_text = "\n".join(current_chunk_rows)
            chunks.append({
                "text": chunk_text,
                "page_number": 1,
                "chunk_index": chunk_index
            })
            chunk_index += 1
            current_chunk_rows = []

    if current_chunk_rows:
        chunk_text = "\n".join(current_chunk_rows)
        chunks.append({
            "text": chunk_text,
            "page_number": 1,
            "chunk_index": chunk_index
        })

    return chunks
