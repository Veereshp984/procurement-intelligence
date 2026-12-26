import os
import uuid
from pathlib import Path

from fastapi import UploadFile, File
from app.ai.extraction.text_extractor import extract_document_text
from app.ai.extraction.requirement_extractor import extract_requirements
from app.schemas.requirement_extraction import RequirementExtractionRequest
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.models.procurement_requirement import ProcurementRequirement
from app.schemas.requirement_bulk import RequirementBulkCreate
from app.core.database import get_db
from app.schemas.procurement_requirement import (
    ProcurementRequirementCreate,
    ProcurementRequirementUpdate,
    ProcurementRequirementResponse
)
from app.services import procurement_requirement_service
from app.models.analysis_session import AnalysisSession
from app.services.requirement_embedding_service import (
    generate_and_save_requirement_embedding
)
from app.models.document_chunk import DocumentChunk
from app.ai.embeddings.requirement_embedder import embed_requirement
from app.models.analysis_session import AnalysisSession
from app.models.requirement_evaluations import Evaluation

REQUIREMENT_UPLOAD_DIR = Path("storage/requirements")

REQUIREMENT_UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)

router = APIRouter(
    prefix="/api",
    tags=["Procurement Requirements"]
)



@router.post(
    "/sessions/{session_id}/requirements",
    response_model=ProcurementRequirementResponse,
    status_code=status.HTTP_201_CREATED
)
def create_requirement(
    session_id: int,
    requirement_data: ProcurementRequirementCreate,
    db: Session = Depends(get_db)
):
    requirement = procurement_requirement_service.create_requirement(
        db, session_id, requirement_data
    )

    if not requirement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found"
        )

    generate_and_save_requirement_embedding(
        db=db,
        requirement_id=requirement.id
    )

    return requirement


@router.get(
    "/sessions/{session_id}/requirements",
    response_model=list[ProcurementRequirementResponse]
)
def get_session_requirements(
    session_id: int,
    db: Session = Depends(get_db)
):
    return procurement_requirement_service.get_session_requirements(
        db, session_id
    )


@router.get(
    "/requirements/{requirement_id}",
    response_model=ProcurementRequirementResponse
)
def get_requirement(
    requirement_id: int,
    db: Session = Depends(get_db)
):
    requirement = procurement_requirement_service.get_requirement_by_id(
        db, requirement_id
    )

    if not requirement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requirement not found"
        )

    return requirement


@router.patch(
    "/requirements/{requirement_id}",
    response_model=ProcurementRequirementResponse
)
def update_requirement(
    requirement_id: int,
    requirement_data: ProcurementRequirementUpdate,
    db: Session = Depends(get_db)
):
    requirement = procurement_requirement_service.get_requirement_by_id(
        db, requirement_id
    )

    if not requirement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requirement not found"
        )

    return procurement_requirement_service.update_requirement(
        db, requirement, requirement_data
    )


@router.delete(
    "/requirements/{requirement_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_requirement(
    requirement_id: int,
    db: Session = Depends(get_db)
):
    requirement = procurement_requirement_service.get_requirement_by_id(
        db, requirement_id
    )

    if not requirement:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Requirement not found"
        )

    procurement_requirement_service.delete_requirement(
        db, requirement
    )




@router.post(
    "/sessions/{session_id}/requirements/upload",
    status_code=status.HTTP_200_OK
)
async def upload_requirement_document(
    session_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    from app.models.analysis_session import AnalysisSession

    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Analysis session not found"
        )

   
    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    
    unique_filename = f"{uuid.uuid4().hex}{extension}"

    file_path = REQUIREMENT_UPLOAD_DIR / unique_filename

    try:
        
        content = await file.read()

        if not content:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        if len(content) > 15 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="File size must not exceed 15 MB"
            )

        file_path.write_bytes(content)

        
        pages = extract_document_text(str(file_path))

        document_text = "\n".join(
            page["text"] for page in pages
        )

        if not document_text.strip():
            raise HTTPException(
                status_code=422,
                detail="No readable text found in document"
            )

        return {
            "message": "Requirement document uploaded successfully",
            "session_id": session_id,
            "filename": file.filename,
            "stored_filename": unique_filename,
            "file_path": str(file_path),
            "page_count": len(pages),
            "document_text": document_text
        }

    except HTTPException:
        raise

    except Exception as e:
        if file_path.exists():
            file_path.unlink()

        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(e)}"
        )

@router.post(
    "/sessions/{session_id}/requirements/extract",
    status_code=status.HTTP_200_OK
)
def extract_session_requirements(
    session_id: int,
    request_data: RequirementExtractionRequest,
    db: Session = Depends(get_db)
):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Analysis session not found"
        )

    filename = Path(request_data.stored_filename).name

    if filename != request_data.stored_filename:
        raise HTTPException(
            status_code=400,
            detail="Invalid filename"
        )

    file_path = REQUIREMENT_UPLOAD_DIR / filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded requirement document not found"
        )

    try:
        pages = extract_document_text(str(file_path))

        document_text = "\n".join(
            page["text"] for page in pages
        )

        if not document_text.strip():
            raise HTTPException(
                status_code=422,
                detail="Document contains no readable text"
            )

        extracted_data = extract_requirements(document_text)

        if not extracted_data.requirements:
            raise HTTPException(
                status_code=422,
                detail="No requirements were extracted"
            )

        existing_evaluation = db.query(Evaluation.id).filter(
            Evaluation.session_id == session_id
        ).first()

        if existing_evaluation:
            raise HTTPException(
                status_code=409,
                detail="Requirements cannot be replaced because evaluations already exist. Reset evaluations first."
            )

        db.query(ProcurementRequirement).filter(
            ProcurementRequirement.session_id == session_id
        ).delete(synchronize_session=False)

        requirements = []

        for item in extracted_data.requirements:
            requirement = ProcurementRequirement(
                session_id=session_id,
                name=item.name,
                description=item.description,
                category=item.category,
                concept=item.concept,
                value_type=item.value_type,
                comparison_method=item.comparison_method,
                operator=item.operator,
                expected_value=item.expected_value,
                expected_value_data=item.expected_value_data,
                unit=item.unit,
                is_mandatory=item.is_mandatory,
                weight=item.weight,
                evidence_required=item.evidence_required,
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
                    "category": requirement.category,
                    "concept": requirement.concept,
                    "value_type": requirement.value_type,
                }
            )

            db.add(chunk)
            requirements.append(requirement)

        db.commit()

        return {
            "message": "Requirements extracted, saved and embedded successfully",
            "session_id": session_id,
            "total_requirements": len(requirements),
            "requirements": [
                {
                "id": req.id,
                "session_id": req.session_id,
                "name": req.name,
                "description": req.description,
                "category": req.category,
                "concept": req.concept,
                "value_type": req.value_type,
                "comparison_method": req.comparison_method,
                "operator": req.operator,
                "expected_value": req.expected_value,
                "expected_value_data": req.expected_value_data,
                "unit": req.unit,
                "is_mandatory": req.is_mandatory,
                "weight": req.weight,
                "evidence_required": req.evidence_required,
                }
            for req in requirements
        ],
            "missing_information": extracted_data.missing_information,
        }
    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Requirement extraction failed: {str(e)}"
        )

@router.post(
    "/sessions/{session_id}/requirements/bulk",
    response_model=list[ProcurementRequirementResponse],
    status_code=status.HTTP_201_CREATED
)
def bulk_create_requirements(
    session_id: int,
    request_data: RequirementBulkCreate,
    db: Session = Depends(get_db)
):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Analysis session not found"
        )

    if not request_data.requirements:
        raise HTTPException(
            status_code=400,
            detail="At least one requirement is required"
        )

    if db.query(Evaluation.id).filter(
        Evaluation.session_id == session_id
    ).first():
        raise HTTPException(
            status_code=409,
            detail="Requirements cannot be replaced because evaluations already exist. Reset evaluations first."
        )

    try:
        # The reviewed list replaces what /extract already saved.
        db.query(ProcurementRequirement).filter(
            ProcurementRequirement.session_id == session_id
        ).delete(synchronize_session=False)

        requirements = [
            ProcurementRequirement(
                session_id=session_id,
                **requirement.model_dump()
            )
            for requirement in request_data.requirements
        ]

        # Save requirements temporarily to obtain their IDs
        db.add_all(requirements)
        db.flush()

        # Generate embeddings and create searchable chunks
        chunks = []

        for requirement in requirements:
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

            chunks.append(chunk)

        db.add_all(chunks)

        db.commit()

        for requirement in requirements:
            db.refresh(requirement)

        return requirements

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to save requirements and generate embeddings"
        )
