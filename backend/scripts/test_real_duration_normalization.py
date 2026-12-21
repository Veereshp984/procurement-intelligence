
from app.core.database import SessionLocal
from app.models.document import Document
from app.models.extracted_vendor_data import ExtractedVendorData
from app.services.normalization_service import normalize_extracted_record


db = SessionLocal()

try:
    documents = db.query(Document).filter(
        Document.session_id == 2,
        Document.id.in_([4, 5, 6, 7]),
    ).order_by(Document.id).all()

    for document in documents:
        fields = db.query(ExtractedVendorData).filter(
            ExtractedVendorData.document_id == document.id,
            ExtractedVendorData.measurement_type == "duration",
        ).order_by(ExtractedVendorData.id).all()

        print(f"\n{'=' * 65}")
        print(f"Document: {document.id} | Vendor ID: {document.vendor_id}")
        print(f"{'=' * 65}")

        for field in fields:
            result = normalize_extracted_record(field)

            print(f"\nField: {field.field_name}")
            print(f"Original value: {field.extracted_value}")
            print(f"Stored unit: {field.unit}")
            print(f"Current normalized value: {field.normalized_value}")
            print(f"Current normalized unit: {field.normalized_unit}")
            print(f"New normalization result: {result}")

finally:
    db.close()
