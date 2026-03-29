from fastapi import APIRouter
from pydantic import BaseModel
import time
import logging

logger = logging.getLogger(__name__)

from app.services.llm import generate_answer
from app.services.embedding import embed_query
from app.services.qdrant_client import search
from app.core.rbac import ROLE_PERMISSIONS

router = APIRouter()

class QueryRequest(BaseModel):
    question: str
    user_role: str = "technician"
    use_reranker: bool = False
    collection_name: str = "rag_docs"


# 🔥 basit token approx (char → token)
def estimate_tokens(text):
    return len(text) // 4  # yaklaşık


def limit_contexts(contexts, max_tokens=512):
    selected = []
    total = 0

    for c in contexts:
        t = estimate_tokens(c)

        if total + t > max_tokens:
            break

        selected.append(c)
        total += t

    return selected


@router.post("/api/query")
def query(data: QueryRequest):
    start_time = time.time()
    question = data.question
    user_role = data.user_role

    # 1️⃣ RBAC
    allowed = ROLE_PERMISSIONS.get(user_role)
    if not allowed:
        return {"error": "Unauthorized role"}

    # 2️⃣ embedding
    query_vector = embed_query(question)

    # 3️⃣ search
    initial_top_k = 15 if data.use_reranker else 5
    results = search(query_vector, top_k=initial_top_k, allowed_departments=allowed, collection_name=data.collection_name)

    if data.use_reranker and results:
        from app.services.reranker import rerank_results
        results = rerank_results(question, results, top_k=5)

    contexts = []
    sources = []

    for r in results:
        payload = r.payload

        contexts.append(payload["text"])

        sources.append({
            "filename": payload["filename"],
            "page_number": payload["page_number"],
            "chunk_excerpt": payload["text"][:200],
            "score": r.score
        })

    # 4️⃣ token limit uygula
    limited_contexts = limit_contexts(contexts, max_tokens=512)

    # 5️⃣ LLM
    answer = generate_answer(question, limited_contexts)

    process_time = round(time.time() - start_time, 2)
    doc_ids = list(set([r.payload.get("doc_id") for r in results if "doc_id" in r.payload]))
    logger.info(f"Query event: doc_ids={doc_ids}, processing_time={process_time}s")

    return {
        "answer": answer,
        "sources": sources
    }