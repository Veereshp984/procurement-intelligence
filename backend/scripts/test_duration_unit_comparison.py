
from app.core.database import SessionLocal
from app.models.extracted_vendor_data import ExtractedVendorData
from app.services.evaluation_service import (
    get_actual_unit,
    get_actual_value,
    compare_numeric,
)

db = SessionLocal()

test_cases = [
    # Warranty response time
    (6, "warranty_response_time", "1", "<=", "working_days"),
    (7, "warranty_response_time", "1", "<=", "working_days"),

    # Delivery period
    (4, "delivery_period", "30", "<=", "days"),
    (5, "delivery_period", "30", "<=", "days"),
    (6, "delivery_period", "30", "<=", "days"),
    (7, "delivery_period", "30", "<=", "days"),

    # Payment deadline
    (4, "payment_terms", "45", "<=", "days"),
]

try:
    for document_id, field_name, expected, operator, expected_unit in test_cases:
        field = db.query(ExtractedVendorData).filter(
            ExtractedVendorData.document_id == document_id,
            ExtractedVendorData.field_name == field_name,
        ).first()

        if not field:
            print(f"\nDocument {document_id}: {field_name} NOT FOUND")
            continue

        actual = get_actual_value(field)
        actual_unit = get_actual_unit(field)

        result, explanation = compare_numeric(
            actual=actual,
            expected=expected,
            operator=operator,
            actual_unit=actual_unit,
            expected_unit=expected_unit,
            measurement_type="duration",
        )

        print(f"\nDocument: {document_id}")
        print(f"Field: {field_name}")
        print(f"Original value: {field.extracted_value}")
        print(f"Actual value: {actual}")
        print(f"Actual unit: {actual_unit}")
        print(f"Expected: {operator} {expected} {expected_unit}")
        print(f"Result: {result.upper()}")
        print(f"Explanation: {explanation}")

finally:
    db.rollback()
    db.close()
