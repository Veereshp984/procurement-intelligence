
from app.core.database import SessionLocal
from app.models.document import Document
from app.models.extracted_vendor_data import ExtractedVendorData
from app.models.session_vendor import SessionVendor

db = SessionLocal()

try:
    vendors = db.query(SessionVendor).filter(
        SessionVendor.session_id == 12
    ).all()

    for vendor in vendors:
        print(f"\n{'=' * 60}")
        print("VENDOR:", vendor.vendor_name)

        documents = db.query(Document).filter(
            Document.session_id == 12,
            Document.vendor_id == vendor.id
        ).all()

        document_ids = [doc.id for doc in documents]

        if not document_ids:
            continue

        fields = db.query(ExtractedVendorData).filter(
            ExtractedVendorData.document_id.in_(document_ids)
        ).all()

        for field in fields:
            name = field.field_name.lower()

            if any(term in name for term in [
                "warranty",
                "response",
                "resolution",
                "standby",
                "repair",
                "support",
                "service",
            ]):
                print(
                    f"\nField: {field.field_name}"
                    f"\nValue: {field.extracted_value}"
                    f"\nMeasurement: {field.measurement_type}"
                    f"\nConfidence: {field.confidence_score}"
                    f"\nVerification: {field.verification_status}"
                    f"\nEvidence: {field.evidence_text}"
                )

finally:
    db.close()
