
from typing import Any

from pydantic import BaseModel, Field, ConfigDict


class ConversationCreateRequest(BaseModel):
    video_id: str = Field(..., min_length=1)

    response_language: str = Field(
        default="English",
        min_length=2,
        max_length=50,
    )

    title: str | None = Field(
        default=None,
        max_length=100,
    )

    model_config = ConfigDict(str_strip_whitespace=True)


class ConversationResponse(BaseModel):
    id: str
    user_id: str
    video_id: str
    title: str | None = None
    response_language: str
    last_message_at: str
    expires_at: str
    created_at: str


class MessageResponse(BaseModel):
    id: str
    conversation_id: str
    role: str
    content: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    token_usage: dict[str, Any] | None = None
    created_at: str


class ConversationDetailResponse(BaseModel):
    conversation: ConversationResponse
    messages: list[MessageResponse]


class ConversationRenameRequest(BaseModel):
    title: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )

    model_config = ConfigDict(str_strip_whitespace=True)
