
from typing import Any

from pydantic import BaseModel, Field, ConfigDict


class ChatRequest(BaseModel):
    conversation_id: str = Field(..., min_length=1)
    question: str = Field(
        ...,
        min_length=1,
        max_length=10000,
    )

    model_config = ConfigDict(str_strip_whitespace=True)


class ChatResponse(BaseModel):
    conversation_id: str

    user_message: dict[str, Any]
    assistant_message: dict[str, Any]

    answer: str
    sources: list[dict[str, Any]] = Field(default_factory=list)

    token_usage: dict[str, Any] | None = None
    model: str
