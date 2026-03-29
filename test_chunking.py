from app.services.chunking import chunk_pages
from app.services.pdf_parser import extract_text_by_page

with open("DocumentForRAG.pdf", "rb") as f:
    pages = extract_text_by_page(f.read())

chunks = chunk_pages(pages)

print(chunks[1]) 
print(len(chunks))