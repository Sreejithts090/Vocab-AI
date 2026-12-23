from __future__ import annotations

import scrapy


class VocabWordItem(scrapy.Item):
    word = scrapy.Field()
    pronunciation = scrapy.Field()
    part_of_speech = scrapy.Field()
    definition = scrapy.Field()
    synonyms = scrapy.Field()
    antonyms = scrapy.Field()
    interview_example = scrapy.Field()
    exam_example = scrapy.Field()
    daily_life_example = scrapy.Field()
    difficulty = scrapy.Field()
    source_name = scrapy.Field()
    source_url = scrapy.Field()
    featured_date = scrapy.Field()
