from sentence_transformers import SentenceTransformer

model = SentenceTransformer("newmindai/Mursit-Base-TR-Retrieval")


def embed_documents(texts, batch_size: int = 8):
    texts = [f"passage: {t}" for t in texts]
    return model.encode(texts, batch_size=batch_size).tolist()


def embed_query(query):
    return model.encode([f"query: {query}"])[0].tolist()