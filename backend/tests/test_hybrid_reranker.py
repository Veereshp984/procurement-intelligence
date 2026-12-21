
from app.core.database import SessionLocal
from app.models.document import Document
from app.ai.retrieval.reranker import hybrid_rerank_search


def test_hybrid_reranker():
    db = SessionLocal()

    try:
        document = db.query(Document).filter(
            Document.id == 2
        ).first()

        assert document is not None

        results = hybrid_rerank_search(
            db=db,
            session_id=document.session_id,
            query="What processor does the vendor offer?",
            top_k=3,
            candidate_k=10
        )

        assert len(results) > 0

        for rank, result in enumerate(results, start=1):
            print("-------------------------")
            print("Final Rank:", rank)
            print("Document ID:", result["document_id"])
            print("Chunk Index:", result["chunk_index"])
            print("Vector Rank:", result["vector_rank"])
            print("BM25 Rank:", result["bm25_rank"])
            print("RRF Score:", result["rrf_score"])
            print("Reranker Score:", result["rerank_score"])
            print("Content:", result["content"][:300])

    finally:
        db.close()
