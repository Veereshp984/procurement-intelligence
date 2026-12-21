
import re
from rank_bm25 import BM25Plus
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.document_chunk import DocumentChunk
from app.models.document import Document
from app.models.procurement_requirement import ProcurementRequirement


def tokenize(text: str) -> list[str]:
    return re.findall(
        r"[a-z0-9]+(?:[-./][a-z0-9]+)*",
        text.lower()
    )


def search_bm25(
    db: Session,
    session_id: int,
    query: str,
    top_k: int = 5
):
    chunks = (
        db.query(DocumentChunk)
        .outerjoin(
            Document,
            DocumentChunk.document_id == Document.id
        )
        .outerjoin(
            ProcurementRequirement,
            DocumentChunk.requirement_id == ProcurementRequirement.id
        )
        .filter(
            func.coalesce(
                Document.session_id,
                ProcurementRequirement.session_id
            ) == session_id
        )
        .all()
    )

    if not chunks:
        return []

    tokenized_content = [
        tokenize(chunk.content)
        for chunk in chunks
    ]

    tokenized_query = tokenize(query)

    bm25 = BM25Plus(tokenized_content)

    scores = bm25.get_scores(tokenized_query)

    ranked_results = sorted(
        zip(chunks, scores),
        key=lambda item: item[1],
        reverse=True
    )[:top_k]

    return [
    {
        "document_id": chunk.document_id,
        "requirement_id": chunk.requirement_id,
        "source_type": (
            "document" if chunk.document_id is not None
            else "requirement"
        ),
        "filename": None,
        "chunk_index": chunk.chunk_index,
        "page_start": chunk.page_start,
        "page_end": chunk.page_end,
        "content": chunk.content,
        "score": float(score)
    }
    for chunk, score in ranked_results
]
