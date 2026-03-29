from qdrant_client import QdrantClient
from qdrant_client.models import VectorParams, Distance, PointStruct
import uuid

COLLECTION_NAME = "rag_docs"

client = QdrantClient(host="localhost", port=6333)


def create_collection(vector_size: int, collection_name: str = COLLECTION_NAME):
    if not client.collection_exists(collection_name):
        client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(
                size=vector_size,
                distance=Distance.COSINE
            )
        )


def insert_chunks(chunks, vectors, doc_id, filename, department, collection_name: str = COLLECTION_NAME):
    points = []

    for chunk, vector in zip(chunks, vectors):
        point_id = str(uuid.uuid4())

        payload = {
            "text": chunk["text"],
            "page_number": chunk["page_number"],
            "chunk_index": chunk["chunk_index"],
            "doc_id": doc_id,
            "filename": filename,
            "department": department
        }

        points.append(
            PointStruct(
                id=point_id,
                vector=vector,
                payload=payload
            )
        )

    client.upsert(
        collection_name=collection_name,
        points=points
    )


def search(query_vector, top_k=5, allowed_departments=None, collection_name: str = COLLECTION_NAME):
    query_filter = None

    if allowed_departments:
        query_filter = {
            "must": [
                {
                    "key": "department",
                    "match": {"any": allowed_departments}
                }
            ]
        }

    results = client.query_points(
        collection_name=collection_name,
        query=query_vector,
        limit=top_k,
        query_filter=query_filter
    )

    return results.points