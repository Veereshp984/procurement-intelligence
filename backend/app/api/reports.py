
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.analysis_session import AnalysisSession
from app.models.report import Report
from app.services.evaluation_service import get_comparison
from app.services.report_service import generate_report_pdf


router = APIRouter(prefix="/api/sessions", tags=["Reports"])


@router.post("/{session_id}/report")
def generate_session_report(
    session_id: int,
    db: Session = Depends(get_db),
):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    comparison = get_comparison(db, session_id)

    if not comparison or not comparison.get("vendors"):
        raise HTTPException(
            status_code=400,
            detail="Run vendor evaluation before generating the report",
        )

    file_path = generate_report_pdf(session_id, comparison)

    report = Report(
        session_id=session_id,
        title=f"Procurement Evaluation Report - Session {session_id}",
        file_path=file_path,
        status="generated",
    )

    db.add(report)
    db.commit()
    db.refresh(report)

    return FileResponse(
        path=file_path,
        media_type="application/pdf",
        filename=Path(file_path).name,
    )
