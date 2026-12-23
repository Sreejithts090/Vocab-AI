from __future__ import annotations

import sys
from pathlib import Path

# Ensure `app` package is importable when running Scrapy from backend/scraper/
_BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

BOT_NAME = "vocab_scraper"

SPIDER_MODULES = ["vocab_scraper.spiders"]
NEWSPIDER_MODULE = "vocab_scraper.spiders"

# Polite, compliant crawling
USER_AGENT = "VocabAIBot/1.0 (+https://vocab-ai.local/bot; educational vocabulary aggregator)"
ROBOTSTXT_OBEY = True

# AutoThrottle & concurrency limits
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 2.0
AUTOTHROTTLE_MAX_DELAY = 30.0
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
DOWNLOAD_DELAY = 2.0
CONCURRENT_REQUESTS = 2
CONCURRENT_REQUESTS_PER_DOMAIN = 1
COOKIES_ENABLED = False

# Timeout & retries
DOWNLOAD_TIMEOUT = 20
RETRY_TIMES = 2

ITEM_PIPELINES = {
    "vocab_scraper.pipelines.PostgresWordPipeline": 300,
}

REQUEST_FINGERPRINTER_IMPLEMENTATION = "2.7"
TWISTED_REACTOR = "twisted.internet.asyncioreactor.AsyncioSelectorReactor"
FEED_EXPORT_ENCODING = "utf-8"
LOG_LEVEL = "INFO"
