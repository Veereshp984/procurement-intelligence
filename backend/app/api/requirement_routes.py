
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.procurement import Procurement, ProcurementRequirement
from app.schemas.requirement import RequirementCreate, RequirementUpdate

router = APIRouter(prefix="", tags=["Requirements"])


@router.post("/procurements/{procurement_id}/requirements/")
def create_requirement(
    procurement_id: int,
    requirement_data: RequirementCreate,
    db: Session = Depends(get_db)
):
    procurement = db.query(Procurement).filter(
        Procurement.id == procurement_id
    ).first()

    if not procurement:
        raise HTTPException(status_code=404, detail="Procurement not found")

    requirement = ProcurementRequirement(
        procurement_id=procurement_id,
        **requirement_data.model_dump()
    )

    db.add(requirement)
    db.commit()
    db.refresh(requirement)

    return requirement


@router.get("/procurements/{procurement_id}/requirements/")
def get_procurement_requirements(
    procurement_id: int,
    db: Session = Depends(get_db)
):
    procurement = db.query(Procurement).filter(
        Procurement.id == procurement_id
    ).first()

    if not procurement:
        raise HTTPException(status_code=404, detail="Procurement not found")

    requirements = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.procurement_id == procurement_id
    ).all()

    return requirements


@router.get("/requirements/{requirement_id}")
def get_requirement(
    requirement_id: int,
    db: Session = Depends(get_db)
):
    requirement = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.id == requirement_id
    ).first()

    if not requirement:
        raise HTTPException(status_code=404, detail="Requirement not found")

    return requirement


@router.put("/requirements/{requirement_id}")
def update_requirement(
    requirement_id: int,
    requirement_data: RequirementUpdate,
    db: Session = Depends(get_db)
):
    requirement = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.id == requirement_id
    ).first()

    if not requirement:
        raise HTTPException(status_code=404, detail="Requirement not found")

    update_data = requirement_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(requirement, key, value)

    db.commit()
    db.refresh(requirement)

    return requirement


@router.delete("/requirements/{requirement_id}")
def delete_requirement(
    requirement_id: int,
    db: Session = Depends(get_db)
):
    requirement = db.query(ProcurementRequirement).filter(
        ProcurementRequirement.id == requirement_id
    ).first()

    if not requirement:
        raise HTTPException(status_code=404, detail="Requirement not found")

    db.delete(requirement)
    db.commit()

    return {"message": "Requirement deleted successfully"}
