from app.core.database import SessionLocal
from app.models.document import Document
from app.models.procurement_requirement import ProcurementRequirement
from app.models.extracted_vendor_data import ExtractedVendorData
from app.services.evaluation_service import find_extracted_candidates

db = SessionLocal()

try:
    requirement_ids = [45, 46, 48, 49, 51]

    requirements = (
        db.query(ProcurementRequirement)
        .filter(
            ProcurementRequirement.id.in_(requirement_ids)
        )
        .order_by(ProcurementRequirement.id)
        .all()
    )

    for requirement in requirements:
        print("\n" + "=" * 70)
        print(f"Requirement: {requirement.id} - {requirement.name}")
        print(f"Concept: {requirement.concept}")

        documents = (
            db.query(Document)
            .filter(
                Document.session_id == 2,
                Document.id.in_([4, 5, 6, 7]),
            )
            .order_by(Document.id)
            .all()
        )

        for document in documents:
            fields = (
                db.query(ExtractedVendorData)
                .filter(
                    ExtractedVendorData.document_id == document.id
                )
                .all()
            )

            candidates = find_extracted_candidates(
                requirement,
                fields,
            )

            print(f"\nDocument {document.id}:")

            for candidate in candidates:
                field = candidate["field"]

                print(
                    f"  {candidate['match_role']} | "
                    f"{candidate['match_type']} | "
                    f"score={candidate['score']} | "
                    f"{field.field_name} | "
                    f"{field.extracted_value}"
                )

finally:
    db.close()