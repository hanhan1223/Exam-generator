"""Example spider for jyeoo.com (菁优网).

This spider demonstrates the scraping pattern for an education question bank.
The CSS/XPath selectors below are **templates** – they will almost certainly
need adjustment because jyeoo.com's HTML structure changes over time.

Usage (standalone)::

    scrapy crawl jyeoo -a subject=数学 -a grade=3

Or via the scraper service API which handles the Scrapy runner lifecycle.
"""

import logging

try:
    import scrapy

    from app.scrapers.items import QuestionItem
    from app.scrapers.spiders.base_spider import BaseQuestionSpider

    class JyeooSpider(BaseQuestionSpider):
        """Scrape questions from jyeoo.com (菁优网)."""

        name = "jyeoo"
        allowed_domains = ["jyeoo.com"]
        start_urls = [
            "https://www.jyeoo.com/math/questions",
        ]

        # ---- constructor ----

        def __init__(self, subject: str = "数学", grade: int = 3, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.subject = subject
            self.grade = grade
            # Adjust start URL based on subject/grade
            self.start_urls = [
                f"https://www.jyeoo.com/{self._subject_code(subject)}/questions?f=grade{grade}",
            ]

        @staticmethod
        def _subject_code(name: str) -> str:
            """Map Chinese subject name to jyeoo URL slug."""
            mapping = {
                "数学": "math",
                "语文": "chinese",
                "英语": "english",
                "科学": "science",
                "物理": "physics",
                "化学": "chemistry",
                "生物": "biology",
            }
            return mapping.get(name, name.lower())

        # ---- parse the listing page ----

        def parse(self, response):
            """Parse the question listing page and follow pagination."""
            self._logger.info("Parsing listing: %s", response.url)

            # Extract individual question links
            # NOTE: selectors are templates – adjust to actual HTML
            question_links = response.css("div.question-item a.title::attr(href)").getall()
            for link in question_links:
                yield response.follow(
                    link,
                    callback=self.parse_question_page,
                    headers={"User-Agent": self._USER_AGENTS[0]},
                )

            # Follow next page
            next_page = response.css("a.next-page::attr(href)").get()
            if next_page:
                yield response.follow(
                    next_page,
                    callback=self.parse,
                    headers={"User-Agent": self._USER_AGENTS[0]},
                )

        # ---- parse a single question page ----

        def parse_question_page(self, response):
            """Extract question data from a single question detail page."""
            self._logger.info("Parsing question: %s", response.url)

            # --- content / stem ---
            content = self.clean_text(
                response.css("div.question-stem::text").get()
                or response.css("div.stem-content").xpath("string()").get()
            )

            # --- options (for multiple choice) ---
            option_elements = response.css("div.question-options li")
            options = []
            for opt in option_elements:
                text = opt.xpath("string()").get()
                if text:
                    options.append(self.clean_text(text))

            # --- answer ---
            answer = self.clean_text(
                response.css("div.answer-content::text").get()
                or response.css("div.answer").xpath("string()").get()
            )

            # --- explanation ---
            explanation = self.clean_text(
                response.css("div.analysis-content").xpath("string()").get()
                or response.css("div.explanation").xpath("string()").get()
            )

            # --- question type detection ---
            question_type = self._detect_type(content, options, response)

            # --- difficulty ---
            difficulty = self._detect_difficulty(response)

            # --- knowledge points ---
            kp_elements = response.css("div.knowledge-points a::text").getall()
            knowledge_points = [self.clean_text(kp) for kp in kp_elements if kp]

            if not content:
                self._logger.debug("Empty content at %s – skipping", response.url)
                return

            item = QuestionItem(
                content=content,
                options=options if options else None,
                answer=answer,
                explanation=explanation,
                question_type=question_type,
                difficulty=difficulty,
                subject=self.subject,
                grade=self.grade,
                source_url=response.url,
                knowledge_points=knowledge_points,
            )
            yield item

        # ---- type / difficulty detection ----

        def _detect_type(self, content: str, options: list, response) -> str:
            """Heuristic: if options exist it's a choice question."""
            if options:
                return "choice"
            # Check for fill-in-the-blank markers
            if "___" in content or "填空" in content:
                return "fill"
            # Check for "判断" (true/false)
            if "判断" in content:
                return "judge"
            return "solve"

        def _detect_difficulty(self, response) -> int:
            """Try to extract difficulty from the page, default to 3."""
            star_el = response.css("span.difficulty-stars::attr(data-level)").get()
            if star_el:
                try:
                    return max(1, min(5, int(star_el)))
                except ValueError:
                    pass
            return 3

except ImportError:
    # scrapy not installed – the spider class simply won't be available.
    pass
