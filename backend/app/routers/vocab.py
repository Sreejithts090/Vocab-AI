from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.goal import LearningGoal
from app.models.user import User
from app.models.vocab import UserWordProgress, Word
from app.schemas.vocab import (
    CompleteWordRequest,
    CompleteWordResponse,
    DailyWordResponse,
    WordListResponse,
    WordResponse,
)
from app.services.streaks import compute_next_streak, local_today, utc_day_bounds_for_local_date

router = APIRouter(prefix="/vocab", tags=["Vocabulary"])


def _get_or_create_goal(db: Session, user_id: uuid.UUID) -> LearningGoal:
    goal = db.execute(
        select(LearningGoal).where(LearningGoal.user_id == user_id)
    ).scalar_one_or_none()
    if goal is None:
        goal = LearningGoal(user_id=user_id)
        db.add(goal)
        db.flush()
    return goal


def _count_completed_today(db: Session, user_id: uuid.UUID, tz_name: str) -> int:
    today = local_today(tz_name)
    start_utc, end_utc = utc_day_bounds_for_local_date(today, tz_name)
    return int(
        db.execute(
            select(func.count(UserWordProgress.id)).where(
                UserWordProgress.user_id == user_id,
                UserWordProgress.completed_at >= start_utc,
                UserWordProgress.completed_at < end_utc,
            )
        ).scalar_one()
    )


def _serialize_word(word: Word, is_completed: bool) -> WordResponse:
    base = WordResponse.model_validate(word)
    return base.model_copy(update={"is_completed": is_completed})


@router.get(
    "/daily",
    response_model=DailyWordResponse,
    summary="Fetch today's featured vocabulary word along with streak and goal progress",
)
def get_daily_word(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyWordResponse:
    goal = _get_or_create_goal(db, current_user.id)
    today = local_today(goal.timezone)

    word = db.execute(
        select(Word).where(Word.featured_date == today)
    ).scalar_one_or_none()

    if word is None:
        word = db.execute(
            select(Word).order_by(
                Word.featured_date.desc().nullslast(),
                Word.created_at.desc(),
            )
        ).scalars().first()

    if word is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No vocabulary words available yet. Run the seed script or scraper.",
        )

    is_completed = (
        db.execute(
            select(UserWordProgress.id).where(
                UserWordProgress.user_id == current_user.id,
                UserWordProgress.word_id == word.id,
            )
        ).scalar_one_or_none()
        is not None
    )

    completed_today = _count_completed_today(db, current_user.id, goal.timezone)
    db.commit()

    return DailyWordResponse(
        word=_serialize_word(word, is_completed),
        completed_today=completed_today,
        daily_target=goal.daily_target,
        current_streak=goal.current_streak,
        longest_streak=goal.longest_streak,
        exam_track=goal.exam_track,
    )


@router.get(
    "/words",
    response_model=WordListResponse,
    summary="Browse and search vocabulary words (paginated)",
)
def list_words(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None, max_length=80),
    difficulty: str | None = Query(default=None, max_length=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WordListResponse:
    filters = []
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Word.word.ilike(pattern),
                Word.definition.ilike(pattern),
            )
        )
    if difficulty and difficulty.strip():
        filters.append(func.lower(Word.difficulty) == difficulty.strip().lower())

    count_stmt = select(func.count(Word.id))
    words_stmt = select(Word)
    if filters:
        count_stmt = count_stmt.where(*filters)
        words_stmt = words_stmt.where(*filters)

    total = int(db.execute(count_stmt).scalar_one())
    offset = (page - 1) * page_size
    words = db.execute(
        words_stmt.order_by(Word.featured_date.desc().nullslast(), Word.created_at.desc())
        .offset(offset)
        .limit(page_size)
    ).scalars().all()

    word_ids = [w.id for w in words]
    completed_ids: set[uuid.UUID] = set()
    if word_ids:
        completed_ids = set(
            db.execute(
                select(UserWordProgress.word_id).where(
                    UserWordProgress.user_id == current_user.id,
                    UserWordProgress.word_id.in_(word_ids),
                )
            ).scalars().all()
        )

    return WordListResponse(
        items=[_serialize_word(w, w.id in completed_ids) for w in words],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/words/{word_id}",
    response_model=WordResponse,
    summary="Fetch a single vocabulary word by ID",
)
def get_word(
    word_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WordResponse:
    word = db.execute(select(Word).where(Word.id == word_id)).scalar_one_or_none()
    if word is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Word not found.")

    is_completed = (
        db.execute(
            select(UserWordProgress.id).where(
                UserWordProgress.user_id == current_user.id,
                UserWordProgress.word_id == word.id,
            )
        ).scalar_one_or_none()
        is not None
    )
    return _serialize_word(word, is_completed)


@router.post(
    "/{word_id}/complete",
    response_model=CompleteWordResponse,
    summary="Mark a vocabulary word as learned and update daily streak",
)
def complete_word(
    word_id: uuid.UUID,
    payload: CompleteWordRequest | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompleteWordResponse:
    word = db.execute(select(Word.id).where(Word.id == word_id)).scalar_one_or_none()
    if word is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Word not found.")

    goal = _get_or_create_goal(db, current_user.id)
    existing = db.execute(
        select(UserWordProgress).where(
            UserWordProgress.user_id == current_user.id,
            UserWordProgress.word_id == word_id,
        )
    ).scalar_one_or_none()

    notes = payload.context_notes.strip() if payload and payload.context_notes else None
    already_completed = existing is not None

    if existing is None:
        progress = UserWordProgress(
            user_id=current_user.id,
            word_id=word_id,
            completed_at=datetime.now(timezone.utc),
            context_notes=notes,
        )
        db.add(progress)
        db.flush()

        today = local_today(goal.timezone)
        new_streak, new_longest, new_last_date = compute_next_streak(
            last_completed_date=goal.last_completed_date,
            current_streak=goal.current_streak,
            longest_streak=goal.longest_streak,
            today=today,
        )
        goal.current_streak = new_streak
        goal.longest_streak = new_longest
        goal.last_completed_date = new_last_date
        db.add(goal)
        completed_at = progress.completed_at
    else:
        if notes is not None:
            existing.context_notes = notes
            db.add(existing)
        completed_at = existing.completed_at

    completed_today = _count_completed_today(db, current_user.id, goal.timezone)
    db.commit()

    return CompleteWordResponse(
        word_id=word_id,
        completed_at=completed_at,
        already_completed=already_completed,
        completed_today=completed_today,
        daily_target=goal.daily_target,
        current_streak=goal.current_streak,
        longest_streak=goal.longest_streak,
    )
