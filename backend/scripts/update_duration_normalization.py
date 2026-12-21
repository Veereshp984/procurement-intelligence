
from app.core.database import SessionLocal
from app.models.extracted_vendor_data import ExtractedVendorData
from app.services.normalization_service import normalize_extracted_record

db = SessionLocal()

try:
    targets = [
        (6, "warranty_response_time"),
        (7, "warranty_response_time"),
    ]

    for document_id, field_name in targets:
        record = db.query(ExtractedVendorData).filter(
            ExtractedVendorData.document_id == document_id,
            ExtractedVendorData.field_name == field_name,
        ).one_or_none()

        if not record:
            raise ValueError(
                f"Record not found: document={document_id}, field={field_name}"
            )

        result = normalize_extracted_record(record)

        if result is None:
            raise ValueError(
                f"Normalization failed for document {document_id}"
            )

        print(f"\nDocument: {document_id}")
        print(f"Original: {record.extracted_value}")
        print(f"Old: {record.normalized_value} {record.normalized_unit}")
        print(f"New: {result['normalized_value']} {result['unit']}")

        record.normalized_value = result["normalized_value"]
        record.normalized_unit = result["unit"]

    db.commit()
    print("\nTargeted normalization update committed.")

except Exception:
    db.rollback()
    raise

finally:
    db.close()
