from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.goal import LearningGoal
from app.models.user import User
from app.models.vocab import UserWordProgress
from app.schemas.goals import LearningGoalResponse, LearningGoalUpdate
from app.services.streaks import local_today, utc_day_bounds_for_local_date

router = APIRouter(prefix="/goals", tags=["Learning Goals"])


def _get_or_create_goal(db: Session, user: User) -> LearningGoal:
    goal = db.execute(
        select(LearningGoal).where(LearningGoal.user_id == user.id)
    ).scalar_one_or_none()
    if goal is None:
        goal = LearningGoal(user_id=user.id)
        db.add(goal)
        db.commit()
        db.refresh(goal)
    return goal


def _completed_today(db: Session, user: User, tz_name: str) -> int:
    today = local_today(tz_name)
    start_utc, end_utc = utc_day_bounds_for_local_date(today, tz_name)
    return int(
        db.execute(
            select(func.count(UserWordProgress.id)).where(
                UserWordProgress.user_id == user.id,
                UserWordProgress.completed_at >= start_utc,
                UserWordProgress.completed_at < end_utc,
            )
        ).scalar_one()
    )


@router.get(
    "",
    response_model=LearningGoalResponse,
    summary="Retrieve the user's learning goal, streak, and today's progress",
)
def get_goals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningGoalResponse:
    goal = _get_or_create_goal(db, current_user)
    completed = _completed_today(db, current_user, goal.timezone)
    return LearningGoalResponse.model_validate(goal).model_copy(
        update={"completed_today": completed}
    )


@router.put(
    "",
    response_model=LearningGoalResponse,
    summary="Update daily target, exam track, reminder time, or timezone",
)
def update_goals(
    payload: LearningGoalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningGoalResponse:
    goal = _get_or_create_goal(db, current_user)
    updates = payload.model_dump(exclude_unset=True)
    for field_name, field_value in updates.items():
        setattr(goal, field_name, field_value)

    db.add(goal)
    db.commit()
    db.refresh(goal)

    completed = _completed_today(db, current_user, goal.timezone)
    return LearningGoalResponse.model_validate(goal).model_copy(
        update={"completed_today": completed}
    )
