"""Scrapy pipeline for persisting scraped questions to the database.

The pipeline validates each ``QuestionItem``, deduplicates by content hash,
and inserts valid questions into the SQLAlchemy-backed ``questions`` table.
"""

import hashlib
import json
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Try to import scrapy; if unavailable the module is still importable but
# the pipeline class is a no-op stub.
# ---------------------------------------------------------------------------
try:
    import scrapy  # noqa: F401 – needed for scrapy.Item type checks
    HAS_SCRAPY = True
except ImportError:
    HAS_SCRAPY = False


def _content_hash(text: str) -> str:
    """Return a hex SHA-256 digest of *text* (used for deduplication)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# QuestionPipeline
# ---------------------------------------------------------------------------

class QuestionPipeline:
    """Validate scraped items and save them to the database.

    Settings (via ``settings.py`` or ``custom_settings``)::

        ITEM_PIPELINES = {
            "app.scrapers.pipelines.QuestionPipeline": 300,
        }
    """

    # Map human-readable difficulty words to integers
    _DIFF_MAP = {
        "easy": 1,
        "medium": 3,
        "hard": 5,
    }

    def open_spider(self, spider) -> None:
        """Create a dedicated DB session for the lifetime of the spider."""
        from app.database import SessionLocal

        self._session = SessionLocal()
        self._seen_hashes: set[str] = set()
        # Pre-load existing content hashes so we skip duplicates across runs
        self._load_existing_hashes()
        logger.info("QuestionPipeline opened for spider %s", spider.name)

    def close_spider(self, spider) -> None:
        self._session.close()
        logger.info("QuestionPipeline closed for spider %s", spider.name)

    def process_item(self, item, spider):
        """Validate, deduplicate, and persist a single question item."""
        # --- basic validation ---
        content = (item.get("content") or "").strip()
        answer = (item.get("answer") or "").strip()
        if not content or not answer:
            logger.debug("Dropping item with empty content or answer")
            return item

        # --- deduplication by content hash ---
        h = _content_hash(content)
        if h in self._seen_hashes:
            logger.debug("Duplicate question skipped (hash=%s)", h[:12])
            return item
        self._seen_hashes.add(h)

        # --- resolve subject / grade IDs ---
        subject_id = self._resolve_subject(item.get("subject"))
        grade_id = self._resolve_grade(item.get("grade"))
        if subject_id is None or grade_id is None:
            logger.warning("Could not resolve subject/grade – skipping item")
            return item

        # --- normalise fields ---
        question_type = item.get("question_type") or "unknown"
        difficulty = self._normalise_difficulty(item.get("difficulty"))
        options = item.get("options")
        if isinstance(options, (list, dict)):
            options = json.dumps(options, ensure_ascii=False)
        explanation = item.get("explanation")
        source_url = item.get("source_url")
        knowledge_points = item.get("knowledge_points") or []

        # --- insert ---
        try:
            from app.models.question import Question

            q = Question(
                subject_id=subject_id,
                grade_id=grade_id,
                question_type=question_type,
                difficulty=difficulty,
                content=content,
                options=options,
                answer=answer,
                explanation=explanation,
                source="scraper",
                source_ref=source_url,
                is_approved=False,
            )
            self._session.add(q)
            self._session.commit()
            logger.debug("Saved question (hash=%s)", h[:12])
        except Exception:
            self._session.rollback()
            logger.exception("Failed to save question")

        return item

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _load_existing_hashes(self) -> None:
        """Pre-populate the seen-hashes set from the database to avoid
        inserting duplicates that were scraped in previous runs."""
        try:
            from app.models.question import Question

            rows = self._session.query(Question.content).filter(
                Question.source == "scraper"
            ).all()
            for (content,) in rows:
                if content:
                    self._seen_hashes.add(_content_hash(content))
        except Exception:
            logger.debug("Could not pre-load existing hashes", exc_info=True)

    def _resolve_subject(self, name: Optional[str]) -> Optional[int]:
        """Look up a Subject by name and return its id."""
        if not name:
            return None
        from app.models.subject import Subject

        subj = self._session.query(Subject).filter(Subject.name == name).first()
        return subj.id if subj else None

    def _resolve_grade(self, grade_val) -> Optional[int]:
        """Accept a grade name (e.g. '三年级') or level (3) and return id."""
        if grade_val is None:
            return None
        from app.models.subject import Grade

        if isinstance(grade_val, int):
            g = self._session.query(Grade).filter(Grade.level == grade_val).first()
        else:
            # Try matching by name
            g = self._session.query(Grade).filter(Grade.name == str(grade_val)).first()
            if g is None:
                # Try extracting a number from the string
                import re
                m = re.search(r"\d+", str(grade_val))
                if m:
                    g = self._session.query(Grade).filter(Grade.level == int(m.group())).first()
        return g.id if g else None

    def _normalise_difficulty(self, val) -> int:
        """Coerce difficulty to an int 1-5."""
        if isinstance(val, int) and 1 <= val <= 5:
            return val
        if isinstance(val, str):
            if val in self._DIFF_MAP:
                return self._DIFF_MAP[val]
            try:
                ival = int(val)
                if 1 <= ival <= 5:
                    return ival
            except ValueError:
                pass
        return 3  # default medium
