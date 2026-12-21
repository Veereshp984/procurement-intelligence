
import re

from sqlalchemy.orm import Session

from app.models.document import Document
from app.models.session_vendor import SessionVendor

from app.ai.retrieval.reranker import hybrid_rerank_search
from app.ai.retrieval.evaluation_retriever import retrieve_evaluation_context
from app.ai.retrieval.answer_generator import generate_answer


def is_vendor_inventory_query(query: str) -> bool:
    normalized_query = query.lower()

    patterns = [
        r"\b(list|show|display|get)\b.*\b(vendors|suppliers)\b",
        r"\b(all|uploaded|available|total)\b.*\b(vendors|suppliers)\b",
        r"\bhow many\b.*\b(vendors|suppliers)\b",
        r"\b(vendors|suppliers)\b.*\b(uploaded|submitted|available)\b",
    ]

    return any(
        re.search(pattern, normalized_query)
        for pattern in patterns
    )


def get_vendor_inventory(db: Session, session_id: int):

    documents = (
        db.query(Document, SessionVendor)
        .outerjoin(
            SessionVendor,
            Document.vendor_id == SessionVendor.id
        )
        .filter(
            Document.session_id == session_id,
            Document.document_type == "vendor_quotation"
        )
        .order_by(Document.id.asc())
        .all()
    )

    vendors = []

    for document, vendor in documents:

        vendor_name = (
            vendor.vendor_name
            if vendor
            else document.detected_vendor_name or "Unidentified vendor"
        )

        vendors.append({
            "document_id": document.id,
            "vendor_name": vendor_name,
            "filename": document.original_filename,
            "identification_status": document.vendor_identification_status,
            "processing_status": document.processing_status
        })

    return vendors


def run_rag_pipeline(
    db,
    session_id: int,
    query: str,
    top_k: int = 3,
    candidate_k: int = 10
):

    # Handle complete vendor inventory questions directly from PostgreSQL.
    if is_vendor_inventory_query(query):

        vendors = get_vendor_inventory(
            db=db,
            session_id=session_id
        )

        if not vendors:
            answer = (
                "## Uploaded Vendors\n\n"
                "No vendor quotation documents were found "
                "in this procurement session."
            )
        else:
            rows = []

            for vendor in vendors:
                rows.append(
                    f"| {vendor['vendor_name']} "
                    f"| {vendor['filename']} "
                    f"| {vendor['identification_status']} "
                    f"| {vendor['processing_status']} |"
                )

            answer = (
                "## Uploaded Vendors\n\n"
                f"Total vendor quotation documents: **{len(vendors)}**\n\n"
                "| Vendor | Document | Identification | Processing |\n"
                "|---|---|---|---|\n"
                + "\n".join(rows)
            )

        sources = [
            {
                "source_type": "vendor_inventory",
                **vendor
            }
            for vendor in vendors
        ]

        return {
            "query": query,
            "answer": answer,
            "sources": sources,
            "retrieved_chunks": []
        }

    # Existing semantic RAG pipeline remains unchanged.
    retrieved_chunks = hybrid_rerank_search(
        db=db,
        session_id=session_id,
        query=query,
        top_k=top_k,
        candidate_k=candidate_k
    )

    evaluation_data = retrieve_evaluation_context(
        db=db,
        session_id=session_id
    )

    evaluation_context = evaluation_data["context"]
    evaluation_sources = evaluation_data["sources"]

    result = generate_answer(
        query=query,
        retrieved_chunks=retrieved_chunks,
        evaluation_context=evaluation_context,
        evaluation_sources=evaluation_sources
    )

    return {
        "query": query,
        "answer": result["answer"],
        "sources": result["sources"],
        "retrieved_chunks": retrieved_chunks
    }
