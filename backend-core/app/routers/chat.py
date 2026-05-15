from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.chat import ChatMessageCreate, ChatMessageRead, ChatSessionCreate, ChatSessionDetailRead, ChatSessionRead
from app.services.chat_service import create_chat_message, create_chat_session, get_chat_session_or_404, list_chat_sessions

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", response_model=ChatSessionRead, status_code=201)
def create_chat_session_endpoint(payload: ChatSessionCreate, db: Session = Depends(get_db)):
    return create_chat_session(db, payload)


@router.get("/sessions", response_model=list[ChatSessionRead])
def list_chat_sessions_endpoint(user_id: int, db: Session = Depends(get_db)):
    return list_chat_sessions(db, user_id)


@router.get("/sessions/{session_id}", response_model=ChatSessionDetailRead)
def get_chat_session_endpoint(session_id: int, db: Session = Depends(get_db)):
    return get_chat_session_or_404(db, session_id)


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageRead])
def list_chat_messages_endpoint(session_id: int, db: Session = Depends(get_db)):
    return get_chat_session_or_404(db, session_id).messages


@router.post("/sessions/{session_id}/messages", response_model=ChatMessageRead, status_code=201)
def create_chat_message_endpoint(session_id: int, payload: ChatMessageCreate, db: Session = Depends(get_db)):
    return create_chat_message(db, session_id, payload)
