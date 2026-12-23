from __future__ import annotations

import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class WordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    word: str
    pronunciation: str
    part_of_speech: str
    definition: str
    synonyms: list[str]
    antonyms: list[str]
    interview_example: str
    exam_example: str
    daily_life_example: str
    difficulty: str
    source_name: str
    source_url: str
    featured_date: date | None = None
    created_at: datetime
    is_completed: bool = False


class DailyWordResponse(BaseModel):
    word: WordResponse
    completed_today: int
    daily_target: int
    current_streak: int
    longest_streak: int
    exam_track: str


class WordListResponse(BaseModel):
    items: list[WordResponse]
    total: int
    page: int
    page_size: int


class CompleteWordRequest(BaseModel):
    context_notes: str | None = Field(default=None, max_length=500)


class CompleteWordResponse(BaseModel):
    word_id: uuid.UUID
    completed_at: datetime
    already_completed: bool
    completed_today: int
    daily_target: int
    current_streak: int
    longest_streak: int
