from app.core.database import SessionLocal
from app.services.embedding_service import generate_and_save_embeddings


def test_generate_and_save_embeddings():
    db = SessionLocal()

    try:
        count = generate_and_save_embeddings(db, document_id=2)

        print(f"Embeddings generated: {count}")

        assert count >= 0

    finally:
        db.close()