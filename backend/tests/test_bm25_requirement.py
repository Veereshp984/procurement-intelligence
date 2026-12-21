
from app.core.database import SessionLocal
from app.ai.retrieval.bm25_search import search_bm25


def test_bm25_requirement():
    db = SessionLocal()

    try:
        results = search_bm25(
            db=db,
            session_id=8,
            query="Minimum RAM 16 GB",
            top_k=5
        )

        for result in results:
            print("\n-------------------------")
            print("Source:", result["source_type"])
            print("Document ID:", result["document_id"])
            print("Requirement ID:", result["requirement_id"])
            print("Content:", result["content"])
            print("BM25 Score:", result["score"])

    finally:
        db.close()


if __name__ == "__main__":
    test_bm25_requirement()
