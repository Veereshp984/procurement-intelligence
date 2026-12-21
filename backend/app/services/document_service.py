
import shutil
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.models.analysis_session import AnalysisSession
from app.models.document import Document
from datetime import datetime, timezone
from app.ai.extraction.text_extractor import extract_document_text
from app.ai.extraction.vendor_identifier import identify_vendor
from app.services.vendor_service import get_or_create_vendor
from app.ai.retrieval.chunker import chunk_document_pages
from app.models.document_chunk import DocumentChunk
from app.services.embedding_service import generate_and_save_embeddings
STORAGE_DIR = Path("storage")
ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def upload_document(
    db: Session,
    session_id: int,
    document_type: str,
    file: UploadFile,
    vendor_id: int | None = None
):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        return None

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Only PDF and DOCX files are supported")

    if vendor_id is not None:
        from app.models.session_vendor import SessionVendor

        vendor = db.query(SessionVendor).filter(
            SessionVendor.id == vendor_id,
            SessionVendor.session_id == session_id
        ).first()

        if not vendor:
            raise ValueError("Vendor does not belong to this analysis session")

    stored_filename = f"{uuid.uuid4().hex}{extension}"
    session_directory = STORAGE_DIR / f"session_{session_id}"
    session_directory.mkdir(parents=True, exist_ok=True)

    file_path = session_directory / stored_filename

    try:
        with file_path.open("wb") as destination:
            shutil.copyfileobj(file.file, destination)

        file_size = file_path.stat().st_size

        document = Document(
            session_id=session_id,
            vendor_id=vendor_id,
            document_type=document_type,
            original_filename=file.filename or stored_filename,
            stored_filename=stored_filename,
            file_path=str(file_path),
            file_type=extension.lstrip("."),
            file_size=file_size,
            processing_status="uploaded"
        )

        db.add(document)
        db.commit()
        db.refresh(document)

        return document

    except Exception:
        db.rollback()
        file_path.unlink(missing_ok=True)
        raise


def get_session_documents(db: Session, session_id: int):
    return db.query(Document).filter(
        Document.session_id == session_id
    ).order_by(Document.uploaded_at.desc()).all()


def get_document_by_id(db: Session, document_id: int):
    return db.query(Document).filter(
        Document.id == document_id
    ).first()


def delete_document(db: Session, document: Document):
    file_path = Path(document.file_path)

    db.delete(document)
    db.commit()

    file_path.unlink(missing_ok=True)
    

def process_document(db: Session, document_id: int):
    document = get_document_by_id(db, document_id)

    if not document:
        return None

    try:
        document.processing_status = "processing"
        db.commit()

        pages = extract_document_text(document.file_path)

        extracted_text = "\n\n".join(
            f"[Page {page['page_number']}]\n{page['text']}"
            for page in pages
        )

        document.extracted_text = extracted_text

        # Delete existing chunks
        db.query(DocumentChunk).filter(
            DocumentChunk.document_id == document_id
        ).delete()

        # Create page-aware chunks
        chunks = chunk_document_pages(
            extracted_pages=pages,
            chunk_size=1000,
            chunk_overlap=200
        )

        for chunk in chunks:
            document_chunk = DocumentChunk(
                document_id=document_id,
                chunk_index=chunk["chunk_index"],
                content=chunk["content"],
                page_start=chunk["page_start"],
                page_end=chunk["page_end"],
                chunk_metadata={
                    "source": document.original_filename
                }
            )

            db.add(document_chunk)

        db.flush()

        # Generate and save embeddings
        generate_and_save_embeddings(db, document_id)

        document.processing_status = "completed"
        document.processed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(document)

        return document

    except Exception:
        db.rollback()

        document = get_document_by_id(db, document_id)

        if document:
            document.processing_status = "failed"
            document.processed_at = datetime.now(timezone.utc)
            db.commit()

        raise


def identify_document_vendor(db: Session, document_id: int):
    document = get_document_by_id(db, document_id)

    if not document:
        return None

    if not document.extracted_text:
        raise ValueError(
            "Document has no extracted text. Process it first."
        )

    result = identify_vendor(document.extracted_text)

    document.detected_vendor_name = result.vendor_name
    document.vendor_identification_confidence = result.confidence
    document.vendor_identification_evidence = (
        result.identification_evidence
    )

    evidence_is_valid = (
        result.identification_evidence is not None
        and result.identification_evidence in document.extracted_text
    )

    if not result.vendor_name:
        document.vendor_identification_status = "unidentified"

    elif not evidence_is_valid:
        document.vendor_identification_status = "needs_review"

    elif result.confidence >= 0.75:
        document.vendor_identification_status = "identified"

    else:
        document.vendor_identification_status = "needs_review"

    try:
        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        raise

    return document


def confirm_document_vendor(
    db: Session,
    document_id: int,
    vendor_name: str | None = None
):
    document = get_document_by_id(db, document_id)

    if not document:
        return None

    confirmed_name = (
        vendor_name.strip()
        if vendor_name and vendor_name.strip()
        else document.detected_vendor_name
    )

    if not confirmed_name:
        raise ValueError("No vendor name available for confirmation")

    vendor = get_or_create_vendor(
        db=db,
        session_id=document.session_id,
        vendor_name=confirmed_name
    )

    document.vendor_id = vendor.id
    document.detected_vendor_name = vendor.vendor_name
    document.vendor_identification_status = "confirmed"

    db.commit()
    db.refresh(document)

    return document