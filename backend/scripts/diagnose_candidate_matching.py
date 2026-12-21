from app.core.database import SessionLocal
from app.models.document import Document
from app.models.procurement_requirement import ProcurementRequirement
from app.models.extracted_vendor_data import ExtractedVendorData

from app.services.evaluation_service import (
    get_field_aliases,
    is_measurement_compatible,
    normalize_name,
)

db = SessionLocal()

try:
    requirement_ids = [45, 51]
    document_ids = [4, 5, 6, 7]

    requirements = (
        db.query(ProcurementRequirement)
        .filter(ProcurementRequirement.id.in_(requirement_ids))
        .order_by(ProcurementRequirement.id)
        .all()
    )

    for requirement in requirements:
        print("\n" + "=" * 70)
        print(f"REQUIREMENT: {requirement.name}")
        print(f"Concept: {requirement.concept}")
        print(f"Value type: {requirement.value_type}")

        aliases = get_field_aliases(requirement.concept)
        print(f"Aliases: {sorted(aliases)}")

        for document_id in document_ids:
            fields = (
                db.query(ExtractedVendorData)
                .filter(
                    ExtractedVendorData.document_id == document_id
                )
                .all()
            )

            print(f"\nDOCUMENT {document_id}")

            for field in fields:
                compatible = is_measurement_compatible(
                    requirement, field
                )

                field_name = normalize_name(field.field_name)
                alias_match = field_name in aliases

                if alias_match or not compatible:
                    print(
                        f"Field: {field.field_name}\n"
                        f"Value: {field.extracted_value}\n"
                        f"Measurement type: {field.measurement_type}\n"
                        f"Compatible: {compatible}\n"
                        f"Alias match: {alias_match}\n"
                    )

finally:
    db.close()