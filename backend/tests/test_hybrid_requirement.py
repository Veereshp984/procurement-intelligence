
from app.core.database import SessionLocal
from app.ai.retrieval.hybrid_search import hybrid_search


def test_hybrid_requirement():
    db = SessionLocal()

    try:
        results = hybrid_search(
            db=db,
            session_id=8,
            query="What is the minimum RAM required?",
            top_k=5
        )

        for result in results:
            print("\n-------------------------")
            print("Source:", result["source_type"])
            print("Document ID:", result["document_id"])
            print("Requirement ID:", result["requirement_id"])
            print("Content:", result["content"])
            print("Vector Rank:", result["vector_rank"])
            print("BM25 Rank:", result["bm25_rank"])
            print("RRF Score:", result["rrf_score"])

    finally:
        db.close()


if __name__ == "__main__":
    test_hybrid_requirement()
