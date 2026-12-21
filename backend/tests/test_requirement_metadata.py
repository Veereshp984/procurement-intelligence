
from app.core.database import SessionLocal
from app.models.procurement_requirement import ProcurementRequirement

db = SessionLocal()

try:
    requirement = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.session_id == 12,
        ProcurementRequirement.name.ilike("%warranty coverage%")
    ).first()

    if requirement:
        print("Name:", requirement.name)
        print("Description:", requirement.description)
        print("Concept:", requirement.concept)
        print("Value type:", requirement.value_type)
        print("Comparison method:", requirement.comparison_method)
        print("Expected value:", requirement.expected_value)
        print("Expected value data:", requirement.expected_value_data)
        print("Normalized expected value:", requirement.normalized_expected_value)
    else:
        print("Warranty Coverage requirement not found.")

finally:
    db.close()
