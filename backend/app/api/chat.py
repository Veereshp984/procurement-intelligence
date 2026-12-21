
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.analysis_session import AnalysisSession
from app.models.chat_message import ChatMessage
from app.schemas.chat import ChatRequest, ChatMessageResponse
from app.ai.retrieval.rag_pipeline import run_rag_pipeline


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/sessions",
    tags=["RAG Chat"]
)


@router.post("/{session_id}/chat")
def chat_with_documents(
    session_id: int,
    request: ChatRequest,
    db: Session = Depends(get_db)
):
    stage = "session_validation"

    try:
        logger.info(
            "Chat request received | Session ID: %s",
            session_id
        )

        session = db.query(AnalysisSession).filter(
            AnalysisSession.id == session_id
        ).first()

        if not session:
            raise HTTPException(
                status_code=404,
                detail="Analysis session not found"
            )

        message = request.message.strip()

        if not message:
            raise HTTPException(
                status_code=400,
                detail="Message cannot be empty"
            )

        stage = "saving_user_message"

        user_message = ChatMessage(
            session_id=session_id,
            role="user",
            content=message
        )

        db.add(user_message)
        db.flush()

        logger.info(
            "User message saved | Session ID: %s",
            session_id
        )

        stage = "rag_pipeline"

        logger.info(
            "RAG pipeline started | Session ID: %s",
            session_id
        )

        result = run_rag_pipeline(
            db=db,
            session_id=session_id,
            query=message,
            top_k=3,
            candidate_k=10
        )

        logger.info(
            "RAG pipeline completed | Session ID: %s",
            session_id
        )

        stage = "response_validation"

        if not isinstance(result, dict):
            raise ValueError(
                "RAG pipeline returned an invalid response"
            )

        answer = result.get("answer")
        sources = result.get("sources", [])

        if not isinstance(answer, str) or not answer.strip():
            raise ValueError(
                "RAG pipeline returned an empty or invalid answer"
            )

        if sources is None:
            sources = []

        if not isinstance(sources, list):
            raise ValueError(
                "RAG pipeline returned invalid sources"
            )

        logger.info(
            "Response validated | Session ID: %s | Sources: %s",
            session_id,
            len(sources)
        )

        stage = "saving_assistant_message"

        assistant_message = ChatMessage(
            session_id=session_id,
            role="assistant",
            content=answer,
            citations=sources
        )

        db.add(assistant_message)

        stage = "database_commit"

        db.commit()
        db.refresh(assistant_message)

        logger.info(
            "Chat response saved successfully | Session ID: %s",
            session_id
        )

        return {
            "user_message": message,
            "answer": answer,
            "sources": sources
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as exc:
        db.rollback()

        logger.exception(
            "Chat request failed | Session ID: %s | Stage: %s | Error: %s",
            session_id,
            stage,
            str(exc)
        )

        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate an answer during {stage}"
        ) from exc


@router.get(
    "/{session_id}/chat",
    response_model=list[ChatMessageResponse]
)
def get_chat_history(
    session_id: int,
    db: Session = Depends(get_db)
):
    session = db.query(AnalysisSession).filter(
        AnalysisSession.id == session_id
    ).first()

    if not session:
        raise HTTPException(
            status_code=404,
            detail="Analysis session not found"
        )

    return (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(
            ChatMessage.created_at.asc(),
            ChatMessage.id.asc()
        )
        .all()
    )
