"""Base spider with common logic for all education-site scrapers.

Provides:
- Configurable download delay (rate limiting)
- User-Agent rotation
- Retry middleware defaults
- Common helper methods for parsing question pages
"""

import logging
import random

try:
    import scrapy

    class BaseQuestionSpider(scrapy.Spider):
        """Abstract base spider for education question websites.

        Subclasses should set ``name``, ``allowed_domains``, ``start_urls``,
        and implement ``parse_question_page`` (and optionally ``parse``).
        """

        # ---- rate limiting ----
        custom_settings = {
            "DOWNLOAD_DELAY": 2,
            "RANDOMIZE_DOWNLOAD_DELAY": True,
            "CONCURRENT_REQUESTS_PER_DOMAIN": 2,
            "RETRY_TIMES": 3,
            "RETRY_HTTP_CODES": [500, 502, 503, 504, 408, 429],
            "ITEM_PIPELINES": {
                "app.scrapers.pipelines.QuestionPipeline": 300,
            },
            "LOG_LEVEL": "INFO",
        }

        # Rotating User-Agents
        _USER_AGENTS = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Safari/605.1.15",
        ]

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self._logger = logging.getLogger(self.name)

        def make_requests_from_url(self, url):
            """Attach a random User-Agent to every request."""
            return scrapy.Request(
                url,
                headers={"User-Agent": random.choice(self._USER_AGENTS)},
                callback=self.parse,
                dont_filter=False,
            )

        def start_requests(self):
            """Override to attach UA to the initial requests."""
            for url in self.start_urls:
                yield scrapy.Request(
                    url,
                    headers={"User-Agent": random.choice(self._USER_AGENTS)},
                    callback=self.parse,
                )

        # ---- convenience helpers ----

        def clean_text(self, text: str | None) -> str:
            """Strip and normalise whitespace."""
            if text is None:
                return ""
            import re
            text = text.strip()
            text = re.sub(r"\s+", " ", text)
            return text

        def extract_options_list(self, container) -> list[str]:
            """Extract a list of option strings from a Scrapy selector or list."""
            if isinstance(container, (list, tuple)):
                return [self.clean_text(o) for o in container if o]
            return []

except ImportError:
    # scrapy not installed – stub so the module is importable
    class BaseQuestionSpider:  # type: ignore[no-redef]
        """Stub when scrapy is not installed."""

        name = "base_question_spider"
        _USER_AGENTS: list[str] = []
