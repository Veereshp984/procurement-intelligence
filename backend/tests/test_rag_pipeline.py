
from app.core.database import SessionLocal
from app.models.document import Document
from app.ai.retrieval.rag_pipeline import run_rag_pipeline


def test_rag_pipeline():
    db = SessionLocal()

    try:
        document = db.query(Document).filter(
            Document.id == 3
        ).first()

        assert document is not None

        result = run_rag_pipeline(
            db=db,
            session_id=document.session_id,
            query="What processor and RAM is Northstar offering?",
            top_k=3,
            candidate_k=10
        )

        print("\nUser Question:")
        print(result["query"])

        print("\nGenerated Answer:")
        print(result["answer"])

        print("\nSources:")
        print(result["sources"])

        print("\nRetrieved Chunks:")
        for chunk in result["retrieved_chunks"]:
            print(
                chunk["chunk_index"],
                chunk["rerank_score"]
            )

        assert result["answer"]
        assert result["retrieved_chunks"]

    finally:
        db.close()
