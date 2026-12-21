from app.core.database import SessionLocal
from app.models.document import Document
from app.ai.retrieval.vector_search import search_similar_chunks


def test_semantic_search():
    db = SessionLocal()

    try:
        document = db.query(Document).filter(
            Document.id == 2
        ).first()

        assert document is not None

        results = search_similar_chunks(
            db=db,
            session_id=document.session_id,
            query="How long is the warranty provided by the vendor?",
            top_k=3
        )

        assert len(results) > 0

        for result in results:
            print("\n-------------------------")
            print("Document ID:", result["document_id"])
            print("Chunk Index:", result["chunk_index"])
            print("Distance:", result["distance"])
            print("Content:", result["content"])

    finally:
        db.close()