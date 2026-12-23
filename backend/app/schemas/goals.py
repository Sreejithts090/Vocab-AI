from __future__ import annotations

import re
import uuid
from datetime import date, datetime
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator

ExamTrack = Literal[
    "Interview & Exam",
    "Tech Interviews",
    "GRE",
    "IELTS",
    "TOEFL",
    "CAT",
    "UPSC",
    "General",
]

_TIME_RE = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


class LearningGoalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    daily_target: int
    exam_track: str
    reminder_time: str
    timezone: str
    notifications_enabled: bool
    current_streak: int
    longest_streak: int
    last_completed_date: date | None = None
    completed_today: int = 0
    updated_at: datetime


class LearningGoalUpdate(BaseModel):
    daily_target: int | None = Field(default=None, ge=1, le=20)
    exam_track: ExamTrack | None = None
    reminder_time: str | None = Field(default=None, description="24-hour HH:MM format.")
    timezone: str | None = Field(default=None, max_length=64)
    notifications_enabled: bool | None = None

    @field_validator("reminder_time")
    @classmethod
    def validate_reminder_time(cls, value: str | None) -> str | None:
        if value is not None and not _TIME_RE.match(value):
            raise ValueError("reminder_time must use 24-hour HH:MM format (e.g., 08:30).")
        return value

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str | None) -> str | None:
        if value is not None:
            try:
                ZoneInfo(value)
            except ZoneInfoNotFoundError as exc:
                raise ValueError(f"Unknown IANA timezone: {value}") from exc
        return value
