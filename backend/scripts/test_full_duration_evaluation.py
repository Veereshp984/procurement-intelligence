
from app.core.database import SessionLocal
from app.models.procurement_requirement import ProcurementRequirement
from app.models.extracted_vendor_data import ExtractedVendorData
from app.services.evaluation_service import evaluate_requirement

db = SessionLocal()

test_cases = [
    # Requirement 45: Delivery Period
    (45, [4, 5, 6, 7]),

    # Requirement 48: Warranty Response Time
    (48, [6, 7]),

    # Requirement 51: Payment Deadline
    (51, [4, 5, 6, 7]),
]

try:
    for requirement_id, document_ids in test_cases:
        requirement = db.query(ProcurementRequirement).filter(
            ProcurementRequirement.id == requirement_id,
            ProcurementRequirement.session_id == 2,
        ).first()

        if not requirement:
            print(f"\nRequirement {requirement_id} NOT FOUND")
            continue

        print("\n" + "=" * 65)
        print(f"Requirement: {requirement.name}")
        print(f"Expected: {requirement.operator} {requirement.expected_value} {requirement.unit}")
        print(f"Value type: {requirement.value_type}")
        print(f"Comparison method: {requirement.comparison_method}")
        print("=" * 65)

        for document_id in document_ids:
            fields = db.query(ExtractedVendorData).filter(
                ExtractedVendorData.document_id == document_id,
            ).all()

            result = evaluate_requirement(
                requirement=requirement,
                extracted_fields=fields,
            )

            print(f"\nDocument: {document_id}")
            print(f"Result: {result['result'].upper()}")
            print(f"Actual value: {result['actual_value']}")
            print(f"Explanation: {result['explanation']}")
            print(f"Evidence ID: {result['extracted_data_id']}")

finally:
    db.rollback()
    db.close()
