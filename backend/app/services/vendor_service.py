import re

from sqlalchemy.orm import Session

from app.models.session_vendor import SessionVendor
from app.models.document import Document
from app.models.procurement_requirement import ProcurementRequirement
from app.models.extracted_vendor_data import ExtractedVendorData
from app.ai.extraction.vendor_data_extractor import extract_vendor_data
from app.services.normalization_service import normalize_and_save_document_data

def normalize_vendor_name(vendor_name: str) -> str:
    normalized_name = vendor_name.strip().lower()
    normalized_name = re.sub(r"[^\w\s]", "", normalized_name)
    normalized_name = re.sub(r"\s+", " ", normalized_name)

    return normalized_name


def get_or_create_vendor(
    db: Session,
    session_id: int,
    vendor_name: str
):
    normalized_name = normalize_vendor_name(vendor_name)

    vendor = db.query(SessionVendor).filter(
        SessionVendor.session_id == session_id,
        SessionVendor.normalized_name == normalized_name
    ).first()

    if vendor:
        return vendor

    vendor = SessionVendor(
        session_id=session_id,
        vendor_name=vendor_name.strip(),
        normalized_name=normalized_name
    )

    db.add(vendor)
    db.commit()
    db.refresh(vendor)

    return vendor


def get_session_vendors(db: Session, session_id: int):
    return db.query(SessionVendor).filter(
        SessionVendor.session_id == session_id
    ).order_by(
        SessionVendor.created_at.desc()
    ).all()
    


def extract_and_save_vendor_data(db: Session, document_id: int):
    try:
        document = db.query(Document).filter(
            Document.id == document_id
        ).first()

        if not document:
            return None

        if not document.extracted_text:
            raise ValueError("Document has no extracted text")

        requirements = db.query(ProcurementRequirement).filter(
            ProcurementRequirement.session_id == document.session_id
        ).all()
        requirement_names = list(dict.fromkeys(
            requirement.concept or requirement.name
            for requirement in requirements
        ))

        result = extract_vendor_data(
            document.extracted_text,
            requirement_names,
        )


        db.query(ExtractedVendorData).filter(
            ExtractedVendorData.document_id == document_id
        ).delete(synchronize_session=False)


        for field in result.extracted_fields:
            extracted_data = ExtractedVendorData(
                document_id=document_id,
                field_name=field.field_name,
                extracted_value=field.extracted_value or "",
                normalized_value=None,
                unit=field.unit,
                normalized_unit=None,
                measurement_type=field.measurement_type,
                confidence_score=field.confidence_score,
                evidence_text=field.evidence_text,
                page_number=field.page_number,
                verification_status="pending"
            )

            db.add(extracted_data)
        db.flush()

        normalization_result = normalize_and_save_document_data(
            db=db,
            document_id=document_id
        )

        db.commit()

        return result

    except Exception:
        db.rollback()
        raise



def get_document_vendor_data(db: Session, document_id: int):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if not document:
        return None

    vendor = None

    if document.vendor_id:
        vendor = db.query(SessionVendor).filter(
            SessionVendor.id == document.vendor_id
        ).first()

    extracted_fields = db.query(ExtractedVendorData).filter(
        ExtractedVendorData.document_id == document_id
    ).order_by(
        ExtractedVendorData.id.asc()
    ).all()

    return {
        "vendor_name": (
            vendor.vendor_name
            if vendor
            else document.detected_vendor_name
        ),
        "document_type": document.document_type,
        "extracted_fields": [
            {
                "field_name": field.field_name,
                "extracted_value": field.extracted_value,
                "normalized_value": field.normalized_value,
                "unit": field.unit,
                "measurement_type": field.measurement_type,
                "confidence_score": (
                    field.confidence_score
                    if field.confidence_score is not None
                    else 0
                ),
                "evidence_text": field.evidence_text,
                "page_number": field.page_number,
            }
            for field in extracted_fields
        ],
    }