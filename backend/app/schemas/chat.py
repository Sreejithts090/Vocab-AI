from __future__ import annotations

import uuid

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=1000)
    word_id: uuid.UUID | None = Field(
        default=None,
        description="Optional word UUID to prioritize contextual explanations for.",
    )


class ChatSource(BaseModel):
    title: str
    source_type: str
    excerpt: str
    similarity: float = Field(..., ge=0.0, le=1.0)


class ChatResponse(BaseModel):
    answer: str
    sources: list[ChatSource]
    provider: str
    model: str
