from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk
from app.ai.embeddings.embedding_service import generate_embedding


def generate_and_save_embeddings(db: Session, document_id: int):
    chunks = db.query(DocumentChunk).filter(
        DocumentChunk.document_id == document_id,
        DocumentChunk.embedding.is_(None)
    ).order_by(DocumentChunk.chunk_index).all()

    if not chunks:
        return 0

    try:
        for chunk in chunks:
            embedding = generate_embedding(chunk.content)
            chunk.embedding = embedding

        db.commit()

        return len(chunks)

    except Exception:
        db.rollback()
        raise