from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Optional
from sqlalchemy import Date, DateTime, ForeignKey, JSON, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Word(Base):
    __tablename__ = "words"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    word: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    pronunciation: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    part_of_speech: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    definition: Mapped[str] = mapped_column(Text, nullable=False)
    synonyms: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    antonyms: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    interview_example: Mapped[str] = mapped_column(Text, nullable=False)
    exam_example: Mapped[str] = mapped_column(Text, nullable=False)
    daily_life_example: Mapped[str] = mapped_column(Text, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="Intermediate", nullable=False)
    source_name: Mapped[str] = mapped_column(String(120), default="Curated", nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    featured_date: Mapped[Optional[date]] = mapped_column(Date, unique=True, index=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )

    progress_entries: Mapped[list["UserWordProgress"]] = relationship(
        back_populates="word", cascade="all, delete-orphan"
    )


class UserWordProgress(Base):
    __tablename__ = "user_word_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "word_id", name="uq_user_word_progress"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    word_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("words.id", ondelete="CASCADE"), index=True, nullable=False
    )
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, index=True, nullable=False
    )
    context_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    user: Mapped["User"] = relationship(back_populates="word_progress")
    word: Mapped["Word"] = relationship(back_populates="progress_entries")
