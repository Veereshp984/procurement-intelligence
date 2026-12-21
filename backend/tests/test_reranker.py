
from app.ai.retrieval.reranker import rerank_results


query = "What processor does the vendor offer?"

results = [
    {
        "document_id": 2,
        "chunk_index": 3,
        "content": "Payment terms: 20% advance and 80% within 30 days."
    },
    {
        "document_id": 2,
        "chunk_index": 1,
        "content": "The laptop is equipped with an Intel Core i7-1365U processor."
    },
    {
        "document_id": 2,
        "chunk_index": 2,
        "content": "The vendor provides a 3-year onsite hardware warranty."
    }
]

reranked_results = rerank_results(
    query=query,
    results=results,
    top_k=3
)

for result in reranked_results:
    print("\nChunk:", result["chunk_index"])
    print("Score:", result["rerank_score"])
    print("Content:", result["content"])
