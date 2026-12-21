
from sqlalchemy.orm import Session

from app.models.procurement_requirement import ProcurementRequirement
from app.models.document_chunk import DocumentChunk

from app.ai.embeddings.requirement_embedder import embed_requirement


def generate_and_save_requirement_embedding(
    db: Session,
    requirement_id: int
):
    requirement = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.id == requirement_id
    ).first()

    if not requirement:
        return None

    try:
        result = embed_requirement(requirement)

        chunk = db.query(DocumentChunk).filter(
            DocumentChunk.requirement_id == requirement_id
        ).first()

        if chunk:
            chunk.content = result["text"]
            chunk.embedding = result["embedding"]

        else:
            chunk = DocumentChunk(
                requirement_id=requirement_id,
                chunk_index=0,
                content=result["text"],
                embedding=result["embedding"],
                chunk_metadata={
                    "source": "manual_requirement",
                    "requirement_name": requirement.name
                }
            )

            db.add(chunk)

        db.commit()
        db.refresh(chunk)

        return chunk

    except Exception:
        db.rollback()
        raise
