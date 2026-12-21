
from sqlalchemy.orm import Session

from app.models.requirement_evaluations import Evaluation
from app.models.requirement_evaluation import RequirementEvaluation
from app.models.session_vendor import SessionVendor
from app.models.procurement_requirement import ProcurementRequirement


def retrieve_evaluation_context(db: Session, session_id: int) -> dict:

    results = (
        db.query(
            Evaluation,
            SessionVendor.vendor_name,
            RequirementEvaluation,
            ProcurementRequirement
        )
        .join(
            SessionVendor,
            Evaluation.vendor_id == SessionVendor.id
        )
        .outerjoin(
            RequirementEvaluation,
            RequirementEvaluation.evaluation_id == Evaluation.id
        )
        .outerjoin(
            ProcurementRequirement,
            RequirementEvaluation.requirement_id == ProcurementRequirement.id
        )
        .filter(Evaluation.session_id == session_id)
        .all()
    )

    if not results:
        return {
            "context": "",
            "sources": []
        }

    vendor_data = {}
    evaluation_sources = []

    for evaluation, vendor_name, req_eval, requirement in results:

        if evaluation.id not in vendor_data:

            vendor_data[evaluation.id] = {
                "vendor_name": vendor_name,
                "overall_score": evaluation.overall_score,
                "recommendation": evaluation.recommendation,
                "summary": evaluation.summary,
                "requirements": []
            }

            evaluation_sources.append({
                "source_type": "evaluation",
                "evaluation_id": evaluation.id,
                "vendor_id": evaluation.vendor_id,
                "vendor_name": vendor_name,
                "overall_score": evaluation.overall_score,
                "recommendation": evaluation.recommendation,
                "summary": evaluation.summary
            })

        if req_eval and requirement:

            requirement_data = {
                "requirement": requirement.name,
                "expected": req_eval.expected_value,
                "actual": req_eval.actual_value or "Not provided",
                "result": req_eval.result,
                "explanation": req_eval.explanation
            }

            vendor_data[evaluation.id]["requirements"].append(
                requirement_data
            )

            evaluation_sources.append({
                "source_type": "requirement_evaluation",
                "evaluation_id": evaluation.id,
                "requirement_evaluation_id": req_eval.id,
                "requirement_id": requirement.id,
                "vendor_id": evaluation.vendor_id,
                "vendor_name": vendor_name,
                "requirement": requirement.name,
                "expected": req_eval.expected_value,
                "actual": req_eval.actual_value,
                "result": req_eval.result,
                "explanation": req_eval.explanation,
                "evidence_text": req_eval.evidence_text
            })

    context_parts = []

    for vendor in vendor_data.values():

        context_parts.append(
            f"""
Vendor: {vendor['vendor_name']}
Overall Score: {vendor['overall_score']}
Eligibility: {vendor['recommendation']}
Summary: {vendor['summary']}

Requirement Evaluation:
"""
        )

        for item in vendor["requirements"]:

            context_parts.append(
                f"""
- Requirement: {item['requirement']}
  Expected: {item['expected']}
  Actual: {item['actual']}
  Result: {item['result']}
  Explanation: {item['explanation']}
"""
            )

    return {
        "context": "\n".join(context_parts),
        "sources": evaluation_sources
    }
