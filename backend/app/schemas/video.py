
from typing import Literal

from pydantic import BaseModel, Field


VideoStatus = Literal[
    "pending",
    "extracting",
    "chunking",
    "embedding",
    "ready",
    "failed",
]


class VideoTranscriptRequest(BaseModel):
    youtube_url: str = Field(
        ...,
        min_length=1,
        description="YouTube video URL or 11-character video ID",
    )

    language_code: str | None = Field(
        default=None,
        description="Optional caption language code, e.g. hi or en",
    )


class TranscriptSegment(BaseModel):
    text: str
    start: float
    duration: float


class TranscriptLanguage(BaseModel):
    language: str
    language_code: str
    is_generated: bool
    is_translatable: bool


class TranscriptChunk(BaseModel):
    chunk_index: int
    video_id: str
    language_code: str
    text: str
    start_time: float
    end_time: float
    token_count: int
    segment_count: int


class VideoTranscriptResponse(BaseModel):
    video_id: str
    language: str
    language_code: str
    is_generated: bool
    available_languages: list[TranscriptLanguage]
    transcript: list[TranscriptSegment]
    total_segments: int
    chunks: list[TranscriptChunk] = Field(default_factory=list)


class VideoIngestionRequest(BaseModel):
    youtube_url: str = Field(
        ...,
        min_length=1,
        description="YouTube video URL",
    )

    language_code: str | None = Field(
        default=None,
        description="Optional transcript language, e.g. en or hi",
    )


class VideoIngestionResponse(BaseModel):
    video_id: str
    youtube_video_id: str
    status: VideoStatus
    message: str


class VideoStatusResponse(BaseModel):
    video_id: str
    youtube_video_id: str
    status: VideoStatus
    error_message: str | None = None
