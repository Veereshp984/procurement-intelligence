
from sqlalchemy.orm import Session

from app.models.analysis_session import AnalysisSession
from app.models.procurement_requirement import ProcurementRequirement
from app.schemas.procurement_requirement import (
    ProcurementRequirementCreate,
    ProcurementRequirementUpdate
)
from app.models.document_chunk import DocumentChunk
from app.ai.embeddings.requirement_embedder import embed_requirement


def create_requirement(
    db: Session,
    session_id: int,
    requirement_data: ProcurementRequirementCreate
):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        return None

    try:
        requirement = ProcurementRequirement(
            session_id=session_id,
            **requirement_data.model_dump()
        )

        db.add(requirement)
        db.flush()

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
        db.commit()
        db.refresh(requirement)

        return requirement

    except Exception:
        db.rollback()
        raise

def get_session_requirements(db: Session, session_id: int):
    return db.query(ProcurementRequirement).filter(
        ProcurementRequirement.session_id == session_id
    ).all()


def get_requirement_by_id(db: Session, requirement_id: int):
    return db.query(ProcurementRequirement).filter(
        ProcurementRequirement.id == requirement_id
    ).first()


def update_requirement(
    db: Session,
    requirement: ProcurementRequirement,
    requirement_data: ProcurementRequirementUpdate
):
    try:
        update_data = requirement_data.model_dump(
            exclude_unset=True
        )

        for field, value in update_data.items():
            setattr(requirement, field, value)

        db.query(DocumentChunk).filter(
            DocumentChunk.requirement_id == requirement.id
        ).delete(synchronize_session=False)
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
        db.commit()
        db.refresh(requirement)

        return requirement

    except Exception:
        db.rollback()
        raise

def delete_requirement(
    db: Session,
    requirement: ProcurementRequirement
):
    try:
        db.query(DocumentChunk).filter(
            DocumentChunk.requirement_id == requirement.id
        ).delete(synchronize_session=False)

        db.delete(requirement)
        db.commit()

    except Exception:
        db.rollback()
        raise