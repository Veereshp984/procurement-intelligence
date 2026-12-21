
from app.core.database import SessionLocal
from app.models.procurement_requirement import ProcurementRequirement
from app.models.document_chunk import DocumentChunk
from app.ai.embeddings.requirement_embedder import embed_requirement


def backfill_requirement_embeddings(session_id: int):
    db = SessionLocal()

    try:
        requirements = (
            db.query(ProcurementRequirement)
            .filter(
                ProcurementRequirement.session_id == session_id
            )
            .all()
        )

        created_count = 0

        for requirement in requirements:

            existing_chunk = db.query(DocumentChunk).filter(
                DocumentChunk.requirement_id == requirement.id
            ).first()

            if existing_chunk:
                continue

            result = embed_requirement(requirement)

            chunk = DocumentChunk(
                requirement_id=requirement.id,
                chunk_index=0,
                content=result["text"],
                embedding=result["embedding"],
                chunk_metadata={
                    "source": "procurement_requirement",
                    "category": requirement.category
                }
            )

            db.add(chunk)
            created_count += 1

        db.commit()

        print(f"Requirements found: {len(requirements)}")
        print(f"Chunks created: {created_count}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    backfill_requirement_embeddings(session_id=8)
