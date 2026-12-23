from __future__ import annotations

from datetime import date, timezone, datetime
from urllib.parse import urlparse

import scrapy

from app.core.config import get_settings
from vocab_scraper.items import VocabWordItem


class DailyWordSpider(scrapy.Spider):
    """Configurable Word-of-the-Day spider respecting robots.txt and AutoThrottle.

    Usage:
        scrapy crawl daily_word
        scrapy crawl daily_word -a url=https://www.merriam-webster.com/word-of-the-day
    """

    name = "daily_word"

    def __init__(self, url: str | None = None, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        if url:
            self.start_urls = [url.strip()]
        else:
            self.start_urls = get_settings().scraper_url_list
        self.allowed_domains = list(
            {urlparse(target).netloc for target in self.start_urls if urlparse(target).netloc}
        )

    def parse(self, response: scrapy.http.Response):
        host = urlparse(response.url).netloc.lower()
        if "merriam-webster.com" in host:
            item = self._parse_merriam_webster(response)
        else:
            item = self._parse_generic(response)

        if item is not None:
            yield item

    def _parse_merriam_webster(self, response: scrapy.http.Response) -> VocabWordItem | None:
        word = (
            response.css("h2.word-header-txt::text").get()
            or response.css(".word-header h1::text").get()
            or response.css("h1::text").get()
        )
        if not word:
            self.logger.warning("Could not extract word header from %s", response.url)
            return None

        pronunciation = response.css(".word-syllables::text").get() or ""
        part_of_speech = response.css(".main-attr::text").get() or ""

        def_parts = response.css(
            ".wod-definition-container p::text, .wod-definition-container p *::text"
        ).getall()
        definition = " ".join(part.strip() for part in def_parts if part.strip())
        if definition.lower().startswith(":"):
            definition = definition.lstrip(": ").strip()

        # Use the first definition sentence cleanly if multiple paragraphs were captured.
        example_parts = response.css(
            ".wod-definition-container p:nth-of-type(2) *::text"
        ).getall()
        scraped_example = " ".join(part.strip() for part in example_parts if part.strip())

        if not definition:
            meta_desc = response.css("meta[name='description']::attr(content)").get() or ""
            definition = meta_desc.strip()

        clean_word = word.strip()
        return VocabWordItem(
            word=clean_word,
            pronunciation=pronunciation.strip(),
            part_of_speech=part_of_speech.strip(),
            definition=definition[:1200],
            synonyms=[],
            antonyms=[],
            interview_example=(
                scraped_example
                or f"During the panel interview, the candidate used '{clean_word.lower()}' effectively to sharpen her analysis."
            ),
            exam_example=(
                f"In verbal reasoning passages, '{clean_word.lower()}' often signals a precise nuance required to eliminate distractor options."
            ),
            daily_life_example=(
                scraped_example
                or f"I tried using '{clean_word.lower()}' in a team update today to keep the message concise."
            ),
            difficulty="Advanced",
            source_name="Merriam-Webster",
            source_url=response.url,
            featured_date=datetime.now(timezone.utc).date(),
        )

    def _parse_generic(self, response: scrapy.http.Response) -> VocabWordItem | None:
        """Fallback parser for custom Word-of-the-Day pages passed via SCRAPER_START_URLS."""
        word = response.css("h1::text").get() or response.css("h2::text").get()
        meta_desc = response.css("meta[name='description']::attr(content)").get() or ""
        first_p = " ".join(
            part.strip() for part in response.css("main p::text, article p::text, p::text").getall()[:2]
            if part.strip()
        )
        definition = meta_desc.strip() or first_p
        if not word or not definition:
            self.logger.warning("Generic parser could not extract word/definition from %s", response.url)
            return None

        clean_word = word.strip()
        domain = urlparse(response.url).netloc
        return VocabWordItem(
            word=clean_word,
            pronunciation="",
            part_of_speech="",
            definition=definition[:1200],
            synonyms=[],
            antonyms=[],
            interview_example=f"Apply '{clean_word.lower()}' clearly when summarizing trade-offs in a structured interview answer.",
            exam_example=f"Practice recognizing '{clean_word.lower()}' in reading comprehension and sentence-equivalence prompts.",
            daily_life_example=f"Use '{clean_word.lower()}' naturally in a short journal entry or conversation today.",
            difficulty="Intermediate",
            source_name=domain or "Web Scraper",
            source_url=response.url,
            featured_date=date.today(),
        )
