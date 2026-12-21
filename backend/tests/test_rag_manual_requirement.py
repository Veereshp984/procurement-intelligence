
from app.core.database import SessionLocal
from app.ai.retrieval.rag_pipeline import run_rag_pipeline

def test_rag_manual_requirement():
    db = SessionLocal()

    try:
        result = run_rag_pipeline(
            db=db,
            session_id=8,
            query="What processor and RAM is Northstar offering?",
            top_k=3,
            candidate_k=10
        )

        print("\n========== RAG ANSWER ==========")
        print(result["answer"])

        print("\n========== SOURCES ==========")

        for source in result["sources"]:
            print(source)

    finally:
        db.close()


if __name__ == "__main__":
    test_rag_manual_requirement()
