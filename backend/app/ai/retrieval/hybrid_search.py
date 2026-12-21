
from app.ai.retrieval.vector_search import search_similar_chunks
from app.ai.retrieval.bm25_search import search_bm25


def hybrid_search(
    db,
    session_id: int,
    query: str,
    top_k: int = 5,
    rrf_constant: int = 60
):
    vector_results = search_similar_chunks(
        db=db,
        session_id=session_id,
        query=query,
        top_k=top_k
    )

    bm25_results = search_bm25(
        db=db,
        session_id=session_id,
        query=query,
        top_k=top_k
    )

    combined_results = {}

    for rank, result in enumerate(vector_results, start=1):

        key = (
            result["source_type"],
            result["document_id"] if result["source_type"] == "document"
            else result["requirement_id"],
            result["chunk_index"]
        )

        if key not in combined_results:
            combined_results[key] = {
                **result,
                "vector_rank": None,
                "bm25_rank": None,
                "rrf_score": 0.0
            }

        combined_results[key]["vector_rank"] = rank

        combined_results[key]["rrf_score"] += (
            1 / (rrf_constant + rank)
        )

    for rank, result in enumerate(bm25_results, start=1):

        key = (
            result["source_type"],
            result["document_id"] if result["source_type"] == "document"
            else result["requirement_id"],
            result["chunk_index"]
        )

        if key not in combined_results:
            combined_results[key] = {
                **result,
                "vector_rank": None,
                "bm25_rank": None,
                "rrf_score": 0.0
            }

        combined_results[key]["bm25_rank"] = rank

        combined_results[key]["rrf_score"] += (
            1 / (rrf_constant + rank)
        )

    ranked_results = sorted(
        combined_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return ranked_results[:top_k]
