
from sqlalchemy.orm import Session
from sqlalchemy import func, literal

from app.models.document_chunk import DocumentChunk
from app.models.document import Document
from app.models.procurement_requirement import ProcurementRequirement

from app.ai.embeddings.embedding_service import generate_embedding


def search_similar_chunks(
    db: Session,
    session_id: int,
    query: str,
    top_k: int = 5
):
    query_embedding = generate_embedding(query)

    distance = DocumentChunk.embedding.cosine_distance(
        query_embedding
    )

    results = (
        db.query(
            DocumentChunk,
            func.coalesce(
                Document.original_filename,
                ProcurementRequirement.name
            ).label("filename"),
            distance.label("distance")
        )
        .outerjoin(
            Document,
            DocumentChunk.document_id == Document.id
        )
        .outerjoin(
            ProcurementRequirement,
            DocumentChunk.requirement_id == ProcurementRequirement.id
        )
        .filter(
            DocumentChunk.embedding.is_not(None),
            func.coalesce(
                Document.session_id,
                ProcurementRequirement.session_id
            ) == session_id
        )
        .order_by(distance)
        .limit(top_k)
        .all()
    )

    return [
        {
            "document_id": chunk.document_id,
            "requirement_id": chunk.requirement_id,
            "source_type": (
                "document" if chunk.document_id is not None
                else "requirement"
            ),
            "filename": filename,
            "chunk_index": chunk.chunk_index,
            "page_start": chunk.page_start,
            "page_end": chunk.page_end,
            "content": chunk.content,
            "distance": float(distance_score)
        }
        for chunk, filename, distance_score in results
    ]
