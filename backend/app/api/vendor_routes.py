
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.database import get_db
from app.models.vendor import Vendor, VendorSubmission
from app.schemas.vendor import VendorCreate, VendorUpdate

router = APIRouter(
    prefix="/vendors",
    tags=["Vendors"]
)


@router.post("/")
def create_vendor(
    vendor_data: VendorCreate,
    db: Session = Depends(get_db)
):
    vendor = Vendor(**vendor_data.model_dump())

    db.add(vendor)

    try:
        db.commit()
        db.refresh(vendor)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Vendor registration number already exists"
        )

    return {
        "message": "Vendor created successfully",
        "vendor": {
            "id": vendor.id,
            "company_name": vendor.company_name,
            "registration_number": vendor.registration_number,
            "email": vendor.email,
            "phone": vendor.phone,
            "status": vendor.status
        }
    }


@router.get("/")
def get_all_vendors(
    db: Session = Depends(get_db)
):
    vendors = db.query(Vendor).all()

    return {
        "total": len(vendors),
        "vendors": [
            {
                "id": vendor.id,
                "company_name": vendor.company_name,
                "registration_number": vendor.registration_number,
                "email": vendor.email,
                "phone": vendor.phone,
                "website": vendor.website,
                "address": vendor.address,
                "country": vendor.country,
                "status": vendor.status
            }
            for vendor in vendors
        ]
    }


@router.get("/{vendor_id}")
def get_vendor_by_id(
    vendor_id: int,
    db: Session = Depends(get_db)
):
    vendor = db.query(Vendor).filter(
        Vendor.id == vendor_id
    ).first()

    if vendor is None:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found"
        )

    return {
        "id": vendor.id,
        "company_name": vendor.company_name,
        "registration_number": vendor.registration_number,
        "email": vendor.email,
        "phone": vendor.phone,
        "website": vendor.website,
        "address": vendor.address,
        "country": vendor.country,
        "status": vendor.status,
        "created_at": vendor.created_at
    }


@router.put("/{vendor_id}")
def update_vendor(
    vendor_id: int,
    vendor_data: VendorUpdate,
    db: Session = Depends(get_db)
):
    vendor = db.query(Vendor).filter(
        Vendor.id == vendor_id
    ).first()

    if vendor is None:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found"
        )

    update_data = vendor_data.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(vendor, key, value)

    db.commit()
    db.refresh(vendor)

    return {
        "message": "Vendor updated successfully",
        "vendor_id": vendor.id,
        "company_name": vendor.company_name,
        "email": vendor.email,
        "phone": vendor.phone,
        "status": vendor.status
    }


@router.delete("/{vendor_id}")
def delete_vendor(
    vendor_id: int,
    db: Session = Depends(get_db)
):
    vendor = db.query(Vendor).filter(
        Vendor.id == vendor_id
    ).first()

    if vendor is None:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found"
        )

    db.delete(vendor)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Cannot delete vendor because submissions are associated with it"
        )

    return {
        "message": "Vendor deleted successfully",
        "vendor_id": vendor_id
    }


@router.get("/{vendor_id}/submissions")
def get_vendor_submissions(
    vendor_id: int,
    db: Session = Depends(get_db)
):
    vendor = db.query(Vendor).filter(
        Vendor.id == vendor_id
    ).first()

    if vendor is None:
        raise HTTPException(
            status_code=404,
            detail="Vendor not found"
        )

    submissions = db.query(VendorSubmission).filter(
        VendorSubmission.vendor_id == vendor_id
    ).all()

    return {
        "vendor_id": vendor.id,
        "company_name": vendor.company_name,
        "total_submissions": len(submissions),
        "submissions": [
            {
                "id": submission.id,
                "procurement_id": submission.procurement_id,
                "quotation_number": submission.quotation_number,
                "quoted_unit_price": submission.quoted_unit_price,
                "quoted_total_price": submission.quoted_total_price,
                "currency": submission.currency,
                "delivery_days": submission.delivery_days,
                "warranty_months": submission.warranty_months,
                "status": submission.status,
                "submitted_at": submission.submitted_at
            }
            for submission in submissions
        ]
    }
