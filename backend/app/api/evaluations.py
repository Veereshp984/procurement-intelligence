
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.services.evaluation_service import (
    evaluate_session,
    get_comparison
)


router = APIRouter(
    prefix="/api/sessions",
    tags=["Vendor Evaluation"]
)


@router.post("/{session_id}/evaluate")
def evaluate_vendors(
    session_id: int,
    db: Session = Depends(get_db)
):
    try:
        result = evaluate_session(db, session_id)

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="Analysis session not found"
            )

        return result

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.get("/{session_id}/comparison")
def compare_vendors(
    session_id: int,
    db: Session = Depends(get_db)
):
    result = get_comparison(db, session_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis session not found"
        )

    return result

