import logging
from dotenv import load_dotenv
load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

from fastapi import FastAPI
from app.api.ingest import router as ingest_router
from app.api.query import router as query_router
from app.services.qdrant_client import client, COLLECTION_NAME

app = FastAPI()

app.include_router(ingest_router)
app.include_router(query_router)


@app.get("/api/health")
def health():
    try:
        client.get_collections()
        qdrant_status = "ok"
    except Exception:
        qdrant_status = "error"
    return {"status": "ok", "qdrant": qdrant_status}

@app.get("/api/documents")
def list_documents():
    try:
        if not client.collection_exists(COLLECTION_NAME):
            return {"documents": []}
            
        docs = {}
        offset = None
        while True:
            records, offset = client.scroll(
                collection_name=COLLECTION_NAME,
                limit=1000,
                offset=offset,
                with_payload=True,
                with_vectors=False
            )
            for r in records:
                p = r.payload
                doc_id = p.get("doc_id")
                if doc_id and doc_id not in docs:
                    docs[doc_id] = {
                        "doc_id": doc_id,
                        "filename": p.get("filename"),
                        "department": p.get("department")
                    }
            if offset is None:
                break
        return {"documents": list(docs.values())}
    except Exception as e:
        return {"error": str(e)}