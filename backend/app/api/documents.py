
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.document import DocumentResponse
from app.services import document_service
from app.schemas.document import (
    DocumentResponse,
    DocumentProcessingResponse,
    VendorIdentificationResponse,
    VendorConfirmationRequest
)
from app.schemas.vendor_data import VendorDataExtractionResponse
from app.services import vendor_service
from app.services import normalization_service




router = APIRouter(
    prefix="/api",
    tags=["Documents"]
)


@router.post(
    "/sessions/{session_id}/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
def upload_document(
    session_id: int,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    vendor_id: int | None = Form(default=None),
    db: Session = Depends(get_db)
):
    try:
        document = document_service.upload_document(
            db=db,
            session_id=session_id,
            document_type=document_type,
            file=file,
            vendor_id=vendor_id
        )

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Analysis session not found"
            )

        return document

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    finally:
        file.file.close()


@router.get(
    "/sessions/{session_id}/documents",
    response_model=list[DocumentResponse]
)
def get_session_documents(
    session_id: int,
    db: Session = Depends(get_db)
):
    return document_service.get_session_documents(db, session_id)


@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse
)
def get_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = document_service.get_document_by_id(db, document_id)

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return document


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    document = document_service.get_document_by_id(db, document_id)

    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    document_service.delete_document(db, document)
    
    
@router.post(
    "/documents/{document_id}/process",
    response_model=DocumentProcessingResponse
)
def process_document(
    document_id: int,
    db: Session = Depends(get_db)
):
    try:
        document = document_service.process_document(db, document_id)

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        return {
            "id": document.id,
            "original_filename": document.original_filename,
            "processing_status": document.processing_status,
            "extracted_text_length": len(document.extracted_text or ""),
            "processed_at": document.processed_at
        }

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Document processing failed: {str(error)}"
        )
        

import logging

logger = logging.getLogger(__name__)

@router.post(
    "/documents/{document_id}/identify-vendor",
    response_model=VendorIdentificationResponse
)
def identify_document_vendor(
    document_id: int,
    db: Session = Depends(get_db)
):
    try:
        document = document_service.identify_document_vendor(
            db, document_id
        )

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        return document

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except Exception as error:
        logger.exception(
            "Vendor identification failed for document_id=%s",
            document_id
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Vendor identification failed"
        ) from error


@router.post(
    "/documents/{document_id}/confirm-vendor",
    response_model=VendorIdentificationResponse
)
def confirm_document_vendor(
    document_id: int,
    confirmation_data: VendorConfirmationRequest,
    db: Session = Depends(get_db)
):
    try:
        document = document_service.confirm_document_vendor(
            db=db,
            document_id=document_id,
            vendor_name=confirmation_data.vendor_name
        )

        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        return document

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )
        
        
        
@router.post(
    "/documents/{document_id}/extract-vendor-data",
    response_model=VendorDataExtractionResponse
)
def extract_document_vendor_data(
    document_id: int,
    db: Session = Depends(get_db)
):
    try:
        result = vendor_service.extract_and_save_vendor_data(
            db=db,
            document_id=document_id
        )

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found"
            )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Vendor data extraction failed"
        )
        
        
@router.post("/documents/{document_id}/normalize")
def normalize_document_data(
    document_id: int,
    db: Session = Depends(get_db)
):
    try:
        result = normalization_service.normalize_and_save_document_data(
            db=db,
            document_id=document_id
        )

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="No extracted vendor data found for this document"
            )

        return result

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Document normalization failed"
        )
        
        



@router.get(
    "/documents/{document_id}/vendor-data",
    response_model=VendorDataExtractionResponse
)
def get_document_vendor_data(
    document_id: int,
    db: Session = Depends(get_db)
):
    result = vendor_service.get_document_vendor_data(
        db=db,
        document_id=document_id
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )

    return result
