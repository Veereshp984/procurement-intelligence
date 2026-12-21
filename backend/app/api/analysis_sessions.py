
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.analysis_session import (
    AnalysisSessionCreate,
    AnalysisSessionUpdate,
    AnalysisSessionResponse
)
from app.services import analysis_session_service


router = APIRouter(
    prefix="/api/sessions",
    tags=["Analysis Sessions"]
)


@router.post(
    "",
    response_model=AnalysisSessionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_analysis_session(
    session_data: AnalysisSessionCreate,
    db: Session = Depends(get_db)
):
    return analysis_session_service.create_session(db, session_data)


@router.get("", response_model=list[AnalysisSessionResponse])
def get_analysis_sessions(db: Session = Depends(get_db)):
    return analysis_session_service.get_all_sessions(db)


@router.get("/{session_id}", response_model=AnalysisSessionResponse)
def get_analysis_session(
    session_id: int,
    db: Session = Depends(get_db)
):
    session = analysis_session_service.get_session_by_id(db, session_id)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found"
        )

    return session


@router.patch("/{session_id}", response_model=AnalysisSessionResponse)
def update_analysis_session(
    session_id: int,
    session_data: AnalysisSessionUpdate,
    db: Session = Depends(get_db)
):
    session = analysis_session_service.get_session_by_id(db, session_id)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found"
        )

    return analysis_session_service.update_session(
        db, session, session_data
    )


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_analysis_session(
    session_id: int,
    db: Session = Depends(get_db)
):
    session = analysis_session_service.get_session_by_id(db, session_id)

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis session not found"
        )

    analysis_session_service.delete_session(db, session)
