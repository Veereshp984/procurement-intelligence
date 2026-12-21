from sqlalchemy.orm import Session

from app.models.document_chunk import DocumentChunk
from app.models.procurement_requirement import ProcurementRequirement


def retrieve_vendor_evidence(
    db: Session,
    requirement_id: int,
    document_id: int,
    top_k: int = 5,
):
    requirement_chunk = db.query(DocumentChunk).filter(
        DocumentChunk.requirement_id == requirement_id,
        DocumentChunk.embedding.isnot(None),
    ).first()

    if not requirement_chunk:
        return []

    results = (
        db.query(
            DocumentChunk,
            DocumentChunk.embedding.cosine_distance(
                requirement_chunk.embedding
            ).label("distance"),
        )
        .filter(
            DocumentChunk.document_id == document_id,
            DocumentChunk.embedding.isnot(None),
        )
        .order_by("distance")
        .limit(top_k)
        .all()
    )

    return [
        {
            "chunk_id": chunk.id,
            "content": chunk.content,
            "page_start": chunk.page_start,
            "page_end": chunk.page_end,
            "similarity_distance": float(distance),
        }
        for chunk, distance in results
    ]