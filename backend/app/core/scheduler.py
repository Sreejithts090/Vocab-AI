from __future__ import annotations

import logging
import subprocess
import sys
from pathlib import Path

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None
_BACKEND_DIR = Path(__file__).resolve().parents[2]


def run_daily_word_job() -> None:
    """Run the Scrapy spider in an isolated subprocess to avoid reactor conflicts."""
    scraper_dir = _BACKEND_DIR / "scraper"
    logger.info("Starting scheduled daily vocabulary scrape.")
    try:
        result = subprocess.run(
            [sys.executable, "-m", "scrapy", "crawl", "daily_word"],
            cwd=str(scraper_dir),
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        if result.returncode != 0:
            logger.error("Daily scraper exited with code %s: %s", result.returncode, result.stderr[-500:])
            return
        logger.info("Daily scraper finished successfully.")
    except Exception:
        logger.exception("Failed to execute scheduled Scrapy spider.")
        return

    # Refresh RAG embeddings for newly scraped words without failing the job if LLM keys are unset.
    try:
        from app.rag.ingest import ingest_all

        stats = ingest_all()
        logger.info("RAG ingestion completed after scrape: %s", stats)
    except Exception as exc:
        logger.warning("Skipping post-scrape RAG ingestion: %s", exc)


def start_scheduler() -> None:
    """Start APScheduler daily cron trigger when SCRAPER_ENABLED is true."""
    global _scheduler
    settings = get_settings()
    if not settings.scraper_enabled:
        logger.info("Daily scraper scheduler is disabled via configuration.")
        return
    if _scheduler is not None and _scheduler.running:
        return

    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(
        run_daily_word_job,
        trigger=CronTrigger(
            hour=settings.scraper_hour_utc,
            minute=settings.scraper_minute_utc,
            timezone="UTC",
        ),
        id="daily_word_scrape",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    scheduler.start()
    _scheduler = scheduler
    logger.info(
        "Scheduled daily word scrape at %02d:%02d UTC.",
        settings.scraper_hour_utc,
        settings.scraper_minute_utc,
    )


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
