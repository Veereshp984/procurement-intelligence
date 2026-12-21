
from sentence_transformers import CrossEncoder


_model = None


def get_reranker():
    global _model

    if _model is None:
        _model = CrossEncoder(
            "cross-encoder/ms-marco-MiniLM-L-6-v2"
        )

    return _model


def rerank_results(
    query: str,
    results: list[dict],
    top_k: int = 5
):
    if not results:
        return []

    model = get_reranker()

    pairs = [
        [query, result["content"]]
        for result in results
    ]

    scores = model.predict(pairs)

    reranked_results = []

    for result, score in zip(results, scores):
        reranked_results.append({
            **result,
            "rerank_score": float(score)
        })

    reranked_results.sort(
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    return reranked_results[:top_k]


def hybrid_rerank_search(
    db,
    session_id: int,
    query: str,
    top_k: int = 5,
    candidate_k: int = 10
):
    from app.ai.retrieval.hybrid_search import hybrid_search

    results = hybrid_search(
        db=db,
        session_id=session_id,
        query=query,
        top_k=candidate_k
    )

    return rerank_results(
        query=query,
        results=results,
        top_k=top_k
    )
