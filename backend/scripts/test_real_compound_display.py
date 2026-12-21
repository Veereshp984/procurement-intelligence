
from app.core.database import SessionLocal
from app.models.procurement_requirement import ProcurementRequirement
from app.models.document import Document
from app.models.extracted_vendor_data import ExtractedVendorData
from app.services.evaluation_service import evaluate_requirement


db = SessionLocal()

try:
    requirement = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.id == 40,
        ProcurementRequirement.session_id == 2,
    ).first()

    if not requirement:
        raise ValueError("Display requirement 40 not found")

    print("\nRequirement:", requirement.name)
    print("Expected:", requirement.expected_value)
    print("Compound data:", requirement.expected_value_data)

    documents = db.query(Document).filter(
        Document.session_id == 2,
        Document.id.in_([4, 5, 6, 7]),
    ).order_by(Document.id).all()

    for document in documents:
        fields = db.query(ExtractedVendorData).filter(
            ExtractedVendorData.document_id == document.id,
        ).order_by(ExtractedVendorData.id).all()

        outcome = evaluate_requirement(requirement, fields)

        print("\nDocument:", document.id)
        print("Vendor ID:", document.vendor_id)
        print("Result:", outcome["result"])
        print("Actual:", outcome["actual_value"])
        print("Explanation:", outcome["explanation"])
        print("Evidence:", outcome["evidence_text"])

finally:
    db.close()
