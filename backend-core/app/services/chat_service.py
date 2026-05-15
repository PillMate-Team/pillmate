from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, selectinload

from app.models.chat import ChatMessage, ChatSession
from app.schemas.chat import ChatMessageCreate, ChatSessionCreate
from app.services.user_service import get_user_or_404


def get_chat_session_or_404(db: Session, session_id: int) -> ChatSession:
    session = (
        db.query(ChatSession)
        .options(selectinload(ChatSession.messages))
        .filter(ChatSession.id == session_id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat session not found.")
    return session


def create_chat_session(db: Session, payload: ChatSessionCreate) -> ChatSession:
    get_user_or_404(db, payload.user_id)
    session = ChatSession(user_id=payload.user_id, title=payload.title)
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def list_chat_sessions(db: Session, user_id: int) -> list[ChatSession]:
    get_user_or_404(db, user_id)
    return (
        db.query(ChatSession)
        .filter(ChatSession.user_id == user_id)
        .order_by(ChatSession.updated_at.desc(), ChatSession.id.desc())
        .all()
    )


def create_chat_message(db: Session, session_id: int, payload: ChatMessageCreate) -> ChatMessage:
    session = get_chat_session_or_404(db, session_id)
    message = ChatMessage(session_id=session_id, role=payload.role, content=payload.content)
    session.updated_at = datetime.utcnow()
    db.add(message)
    db.commit()
    db.refresh(message)
    return message
