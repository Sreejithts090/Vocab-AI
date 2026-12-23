from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def safe_zoneinfo(tz_name: str | None) -> ZoneInfo:
    if tz_name:
        try:
            return ZoneInfo(tz_name)
        except ZoneInfoNotFoundError:
            pass
    return ZoneInfo("UTC")


def local_today(tz_name: str | None) -> date:
    return datetime.now(safe_zoneinfo(tz_name)).date()


def utc_day_bounds_for_local_date(target_date: date, tz_name: str | None) -> tuple[datetime, datetime]:
    tz = safe_zoneinfo(tz_name)
    start_local = datetime(target_date.year, target_date.month, target_date.day, tzinfo=tz)
    end_local = start_local + timedelta(days=1)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)


def compute_next_streak(
    *,
    last_completed_date: date | None,
    current_streak: int,
    longest_streak: int,
    today: date,
) -> tuple[int, int, date]:
    """Update daily learning streak safely across consecutive or repeated completions."""
    if last_completed_date == today:
        new_streak = max(current_streak, 1)
    elif last_completed_date == today - timedelta(days=1):
        new_streak = current_streak + 1
    else:
        new_streak = 1

    new_longest = max(longest_streak, new_streak)
    return new_streak, new_longest, today
