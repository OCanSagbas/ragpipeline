from fastapi import APIRouter, UploadFile, File, HTTPException
import time
import uuid
import logging

logger = logging.getLogger(__name__)

from app.services.pdf_parser import extract_text_by_page
from app.services.chunking import chunk_pages
from app.services.embedding import embed_documents
from app.services.qdrant_client import create_collection, insert_chunks

router = APIRouter()


@router.post("/api/ingest")
async def ingest_pdf(
    file: UploadFile = File(...),
    department: str = "maintenance",
    collection_name: str = "rag_docs"
):
    start_time = time.time()

    if not file.filename.endswith((".pdf", ".csv", ".xlsx")):
        raise HTTPException(status_code=400, detail="Only PDF, CSV, and XLSX files are allowed")

    try:
        file_bytes = await file.read()

        if file.filename.endswith(".pdf"):
            pages = extract_text_by_page(file_bytes)
            if not pages:
                raise HTTPException(status_code=400, detail="No extractable text found in PDF")
            chunks = chunk_pages(pages, start_page=4)
            page_count = len(pages)
        else:
            from app.services.structured_parser import parse_structured_file
            chunks = parse_structured_file(file_bytes, file.filename, rows_per_chunk=5)
            page_count = 1

        if not chunks:
            raise HTTPException(status_code=400, detail="No valid chunks generated")

        # 3️⃣ embedding
        texts = [c["text"] for c in chunks]
        vectors = embed_documents(texts)

        # 4️⃣ collection oluştur (ilk sefer)
        create_collection(len(vectors[0]), collection_name=collection_name)

        # 5️⃣ doc id üret
        doc_id = str(uuid.uuid4())

        # 6️⃣ Qdrant insert
        insert_chunks(
            chunks=chunks,
            vectors=vectors,
            doc_id=doc_id,
            filename=file.filename,
            department=department,
            collection_name=collection_name
        )

        process_time = round(time.time() - start_time, 2)
        
        logger.info(f"Ingestion event: doc_id={doc_id}, processing_time={process_time}s")

        # ✅ response
        return {
            "doc_id": doc_id,
            "filename": file.filename,
            "page_count": page_count,
            "chunk_count": len(chunks),
            "status": "success",
            "processing_time_sec": process_time
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))