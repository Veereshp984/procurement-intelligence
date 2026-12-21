from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.vendor import VendorResponse
from app.services import vendor_service


router = APIRouter(
    prefix="/api",
    tags=["Vendors"]
)


@router.get(
    "/sessions/{session_id}/vendors",
    response_model=list[VendorResponse]
)
def get_session_vendors(
    session_id: int,
    db: Session = Depends(get_db)
):
    vendors = vendor_service.get_session_vendors(db, session_id)

    return vendors