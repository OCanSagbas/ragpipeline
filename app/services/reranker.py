import torch

_model = None

def get_reranker_model():
    global _model
    if _model is None:
        from transformers import AutoModelForSequenceClassification
        MODEL_NAME = "jinaai/jina-reranker-v2-base-multilingual"
        _model = AutoModelForSequenceClassification.from_pretrained(
            MODEL_NAME,
            torch_dtype=torch.float32,
            trust_remote_code=True,
        )
        _model.eval()
    return _model

def rerank_results(query: str, results: list, top_k: int = 5):
    if not results:
        return []
        
    model = get_reranker_model()
    sentence_pairs = [[query, r.payload["text"]] for r in results]
    
    with torch.no_grad():
        scores = model.compute_score(sentence_pairs)
        
    if isinstance(scores, float):
        scores = [scores]
    elif hasattr(scores, 'tolist'):
        scores = scores.tolist()
        
    # Use zip to assign new scores
    for r, score in zip(results, scores):
        r.score = float(score)
        
    results.sort(key=lambda x: x.score, reverse=True)
    return results[:top_k]
