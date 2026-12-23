from __future__ import annotations

import logging
import re
from datetime import date

from scrapy.exceptions import DropItem
from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models.vocab import Word

logger = logging.getLogger(__name__)
_WHITESPACE_RE = re.compile(r"\s+")


def _clean_text(value: str | None, max_len: int | None = None) -> str:
    if not value:
        return ""
    cleaned = _WHITESPACE_RE.sub(" ", str(value)).strip()
    if max_len is not None:
        return cleaned[:max_len]
    return cleaned


def _clean_list(values: list[str] | None) -> list[str]:
    if not values:
        return []
    seen: set[str] = set()
    output: list[str] = []
    for raw in values:
        cleaned = _clean_text(raw, max_len=60).lower()
        if cleaned and cleaned not in seen:
            seen.add(cleaned)
            output.append(cleaned)
    return output[:10]


class PostgresWordPipeline:
    """Validate, deduplicate by normalized word, and save scraped items via SQLAlchemy ORM."""

    def __init__(self) -> None:
        self._seen_words: set[str] = set()
        self._db = None

    def open_spider(self, spider) -> None:  # noqa: ARG002
        self._db = SessionLocal()

    def close_spider(self, spider) -> None:  # noqa: ARG002
        if self._db is not None:
            self._db.close()
            self._db = None

    def process_item(self, item, spider):  # noqa: ARG002
        raw_word = _clean_text(item.get("word"), max_len=100)
        if not raw_word:
            raise DropItem("Missing required field: word")

        normalized = raw_word.lower()
        if normalized in self._seen_words:
            raise DropItem(f"Duplicate word in current crawl: {raw_word}")

        definition = _clean_text(item.get("definition"))
        if len(definition) < 5:
            raise DropItem(f"Insufficient definition for word: {raw_word}")

        self._seen_words.add(normalized)

        assert self._db is not None
        existing = self._db.execute(
            select(Word.id).where(func.lower(Word.word) == normalized)
        ).scalar_one_or_none()
        if existing is not None:
            raise DropItem(f"Word already exists in database: {raw_word}")

        featured_date = item.get("featured_date")
        if isinstance(featured_date, date):
            date_taken = self._db.execute(
                select(Word.id).where(Word.featured_date == featured_date)
            ).scalar_one_or_none()
            if date_taken is not None:
                featured_date = None
        else:
            featured_date = None

        display_word = raw_word[0].upper() + raw_word[1:]
        base_example = f"Using '{normalized}' precisely elevates clarity in formal communication."

        record = Word(
            word=display_word,
            pronunciation=_clean_text(item.get("pronunciation"), max_len=120),
            part_of_speech=_clean_text(item.get("part_of_speech"), max_len=50),
            definition=definition,
            synonyms=_clean_list(item.get("synonyms")),
            antonyms=_clean_list(item.get("antonyms")),
            interview_example=_clean_text(item.get("interview_example")) or base_example,
            exam_example=_clean_text(item.get("exam_example")) or base_example,
            daily_life_example=_clean_text(item.get("daily_life_example")) or base_example,
            difficulty=_clean_text(item.get("difficulty"), max_len=20) or "Intermediate",
            source_name=_clean_text(item.get("source_name"), max_len=120) or "Web Scraper",
            source_url=_clean_text(item.get("source_url"), max_len=500),
            featured_date=featured_date,
        )
        try:
            self._db.add(record)
            self._db.commit()
            logger.info("Saved new scraped word: %s", display_word)
        except Exception:
            self._db.rollback()
            raise
        return item
