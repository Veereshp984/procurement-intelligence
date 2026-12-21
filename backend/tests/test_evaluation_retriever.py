
from app.core.database import SessionLocal
from app.ai.retrieval.evaluation_retriever import retrieve_evaluation_context


def test_evaluation_retriever():
    db = SessionLocal()

    try:
        result = retrieve_evaluation_context(
            db=db,
            session_id=8
        )

        print("\n========== EVALUATION CONTEXT ==========\n")
        print(result["context"])

        assert isinstance(result, dict)
        assert "context" in result
        assert "sources" in result

        assert isinstance(result["context"], str)
        assert isinstance(result["sources"], list)

        if result["context"]:
            assert "NORTHSTAR" in result["context"].upper()
            assert "BLUEPEAK" in result["context"].upper()

        print("\nEvaluation retrieval test passed!")

    finally:
        db.close()


if __name__ == "__main__":
    test_evaluation_retriever()
