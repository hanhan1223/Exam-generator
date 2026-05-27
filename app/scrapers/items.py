"""Scrapy Item definitions for the question scraper."""

try:
    import scrapy

    class QuestionItem(scrapy.Item):
        """A single scraped question."""

        content = scrapy.Field()           # Question text / stem
        options = scrapy.Field()           # List of option strings (for multiple-choice)
        answer = scrapy.Field()            # Correct answer
        explanation = scrapy.Field()       # Solution explanation
        question_type = scrapy.Field()     # choice / fill / solve / judge / short_answer
        difficulty = scrapy.Field()        # 1-5 integer
        subject = scrapy.Field()           # Subject name (e.g. "数学")
        grade = scrapy.Field()             # Grade name or level (e.g. "三年级" or 3)
        source_url = scrapy.Field()        # URL where the question was found
        knowledge_points = scrapy.Field()  # List of knowledge-point strings

except ImportError:
    # scrapy is not installed – provide a placeholder so the rest of the
    # package can still be imported without error.
    class QuestionItem:  # type: ignore[no-redef]
        """Placeholder when scrapy is not installed."""

        def __init__(self, **kwargs):
            for k, v in kwargs.items():
                setattr(self, k, v)
