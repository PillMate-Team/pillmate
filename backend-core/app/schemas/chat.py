from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


ChatRole = Literal["user", "assistant", "system"]


class ChatSessionCreate(BaseModel):
    user_id: int
    title: str | None = Field(default=None, max_length=100)


class ChatMessageCreate(BaseModel):
    role: ChatRole
    content: str = Field(..., min_length=1)


class ChatSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str | None
    created_at: datetime
    updated_at: datetime


class ChatMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: int
    role: str
    content: str
    created_at: datetime


class ChatSessionDetailRead(ChatSessionRead):
    messages: list[ChatMessageRead] = Field(default_factory=list)
