import fitz  # PyMuPDF
import re

def clean_text(text: str) -> str:
    text = text.replace("\xad", "")
    text = re.sub(r"(\w+)-\n(\w+)", r"\1\2", text)
    text = text.replace("\n", " ")
    text = " ".join(text.split())
    return text

def extract_text_by_page(file_bytes: bytes):
    doc = fitz.open(stream=file_bytes, filetype="pdf")

    pages = []

    for page_num, page in enumerate(doc, start=1):
        raw_text = page.get_text().strip()

        if raw_text:
            cleaned = clean_text(raw_text)

            pages.append({
                "page_number": page_num,
                "text": cleaned
            })
    if not pages:
        raise ValueError("No extractable text found in PDF")

    return pages

with open("DocumentForRAG.pdf", "rb") as f:
    pages = extract_text_by_page(f.read())

print(pages[1])