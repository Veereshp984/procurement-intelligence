from app.core.database import SessionLocal
from app.models.document import Document
from app.ai.retrieval.bm25_search import search_bm25


def test_bm25_search():
    db = SessionLocal()

    try:
        document = db.query(Document).filter(
            Document.id == 2
        ).first()

        assert document is not None

        results = search_bm25(
            db=db,
            session_id=document.session_id,
            query="Intel Core i7-1365U processor",
            top_k=3
        )

        assert len(results) > 0

        for result in results:
            print("\n-------------------------")
            print("Document ID:", result["document_id"])
            print("Chunk Index:", result["chunk_index"])
            print("BM25 Score:", result["score"])
            print("Content:", result["content"])

    finally:
        db.close()