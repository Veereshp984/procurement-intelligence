
from sqlalchemy.orm import Session

from app.models.analysis_session import AnalysisSession
from app.schemas.analysis_session import (
    AnalysisSessionCreate,
    AnalysisSessionUpdate
)


def create_session(db: Session, session_data: AnalysisSessionCreate):
    session = AnalysisSession(
        title=session_data.title,
        description=session_data.description
    )

    db.add(session)
    db.commit()
    db.refresh(session)

    return session


def get_all_sessions(db: Session):
    return db.query(AnalysisSession).order_by(
        AnalysisSession.created_at.desc()
    ).all()


def get_session_by_id(db: Session, session_id: int):
    return db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()


def update_session(
    db: Session,
    session: AnalysisSession,
    session_data: AnalysisSessionUpdate
):
    update_data = session_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(session, field, value)

    db.commit()
    db.refresh(session)

    return session


def delete_session(db: Session, session: AnalysisSession):
    db.delete(session)
    db.commit()
