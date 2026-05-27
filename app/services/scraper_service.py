"""Scraper management service.

Provides methods to start Scrapy crawl jobs, track their progress,
and list available scrape sources.  Scrapy runs in a background thread
so it does not block the FastAPI event loop.

If the ``scrapy`` package is not installed, every method degrades
gracefully and returns an informative error instead of crashing.
"""

import json
import logging
import threading
from datetime import datetime
from typing import Optional

from sqlalchemy.orm import Session

from app.models.scrape import ScrapeJob, ScrapeSource

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Check whether scrapy is available
# ---------------------------------------------------------------------------
try:
    from scrapy.crawler import CrawlerProcess
    from scrapy.utils.project import get_project_settings
    HAS_SCRAPY = True
except ImportError:
    HAS_SCRAPY = False
    logger.info("scrapy is not installed – scraper service will be unavailable")


# ---------------------------------------------------------------------------
# Spider registry – maps spider_class string to the actual class
# ---------------------------------------------------------------------------
_SPIDER_REGISTRY: dict[str, type] = {}


def _build_spider_registry() -> None:
    """Lazily import spider classes and populate the registry."""
    if not HAS_SCRAPY:
        return
    try:
        from app.scrapers.spiders.jyeoo_spider import JyeooSpider
        _SPIDER_REGISTRY["JyeooSpider"] = JyeooSpider
    except Exception:
        logger.debug("Could not load JyeooSpider", exc_info=True)


class ScraperService:
    """Manage scrape sources and jobs."""

    # ------------------------------------------------------------------
    # Sources
    # ------------------------------------------------------------------

    def get_sources(self, db: Session) -> list[dict]:
        """Return all scrape sources."""
        sources = db.query(ScrapeSource).order_by(ScrapeSource.id).all()
        return [
            {
                "id": s.id,
                "name": s.name,
                "base_url": s.base_url,
                "spider_class": s.spider_class,
                "is_active": s.is_active,
                "last_scraped_at": s.last_scraped_at.isoformat() if s.last_scraped_at else None,
                "config": s.config,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sources
        ]

    def add_source(
        self,
        name: str,
        base_url: str,
        spider_class: str,
        config: Optional[str] = None,
        db: Session = None,
    ) -> dict:
        """Create a new scrape source."""
        source = ScrapeSource(
            name=name,
            base_url=base_url,
            spider_class=spider_class,
            is_active=True,
            config=config,
        )
        db.add(source)
        db.commit()
        db.refresh(source)
        return {
            "id": source.id,
            "name": source.name,
            "base_url": source.base_url,
            "spider_class": source.spider_class,
            "is_active": source.is_active,
        }

    # ------------------------------------------------------------------
    # Jobs
    # ------------------------------------------------------------------

    def get_jobs(self, db: Session, source_id: Optional[int] = None) -> list[dict]:
        """Return scrape jobs, optionally filtered by source."""
        query = db.query(ScrapeJob)
        if source_id is not None:
            query = query.filter(ScrapeJob.source_id == source_id)
        jobs = query.order_by(ScrapeJob.id.desc()).all()
        return [self._job_to_dict(j) for j in jobs]

    def get_job_status(self, job_id: int, db: Session) -> dict:
        """Return the current status of a scrape job."""
        job = db.get(ScrapeJob, job_id)
        if job is None:
            return {"error": "Job not found"}
        return self._job_to_dict(job)

    def start_scrape(
        self,
        source_id: int,
        db: Session,
        extra_args: Optional[dict] = None,
    ) -> dict:
        """Start a scrape job for the given source in a background thread.

        Returns the newly created job record, or an error dict.
        """
        if not HAS_SCRAPY:
            return {"error": "scrapy is not installed – scraping is unavailable"}

        source = db.get(ScrapeSource, source_id)
        if source is None:
            return {"error": "Source not found"}
        if not source.is_active:
            return {"error": "Source is inactive"}

        _build_spider_registry()
        spider_cls = _SPIDER_REGISTRY.get(source.spider_class)
        if spider_cls is None:
            return {"error": f"Unknown spider class: {source.spider_class}"}

        # Create job record
        job = ScrapeJob(
            source_id=source_id,
            status="running",
            started_at=datetime.utcnow(),
        )
        db.add(job)
        db.commit()
        db.refresh(job)

        # Parse optional source config
        spider_kwargs = {}
        if source.config:
            try:
                spider_kwargs = json.loads(source.config)
            except (json.JSONDecodeError, TypeError):
                pass
        if extra_args:
            spider_kwargs.update(extra_args)

        # Launch in a background thread
        t = threading.Thread(
            target=self._run_spider,
            args=(job.id, spider_cls, spider_kwargs),
            daemon=True,
        )
        t.start()

        return self._job_to_dict(job)

    # ------------------------------------------------------------------
    # Internal: run Scrapy in a thread
    # ------------------------------------------------------------------

    def _run_spider(self, job_id: int, spider_cls: type, spider_kwargs: dict) -> None:
        """Execute a Scrapy spider in its own process/crawler and update the
        job record when done.

        Runs inside a daemon thread started by ``start_scrape``.
        """
        from app.database import SessionLocal

        db = SessionLocal()
        try:
            # Build Scrapy settings
            settings = get_project_settings()
            settings.setmodule("app.scrapers.pipelines", priority="cmdline")
            settings.set("ITEM_PIPELINES", {"app.scrapers.pipelines.QuestionPipeline": 300})
            settings.set("LOG_LEVEL", "INFO")
            settings.set("REQUEST_FINGERPRINTER_IMPLEMENTATION", "2.7")

            process = CrawlerProcess(settings)
            crawler = process.create_crawler(spider_cls)

            # We need to capture stats after the crawl finishes
            from twisted.internet import reactor

            def _on_shutdown(stats):
                """Called when the reactor is about to stop."""
                try:
                    job = db.get(ScrapeJob, job_id)
                    if job:
                        items_scraped = stats.get("item_scraped_count", 0)
                        job.questions_found = items_scraped
                        # questions_saved is incremented by the pipeline
                        # but we can also use item_scraped_count as a proxy
                        job.questions_saved = items_scraped
                        job.status = "completed"
                        job.completed_at = datetime.utcnow()

                        # Update source last_scraped_at
                        source = db.get(ScrapeSource, job.source_id)
                        if source:
                            source.last_scraped_at = datetime.utcnow()
                        db.commit()
                except Exception:
                    logger.exception("Failed to update job %s after crawl", job_id)
                    db.rollback()
                finally:
                    db.close()

            # Use a crawler hook to capture stats
            def _spider_closed(spider, reason):
                stats = crawler.stats.get_stats()
                _on_shutdown(stats)

            crawler.signals.connect(_spider_closed, signal=__import__("scrapy").signals.spider_closed)

            process.crawl(crawler, **spider_kwargs)
            process.start()  # blocks until the crawl is finished

        except Exception:
            logger.exception("Scrape job %s failed", job_id)
            try:
                job = db.get(ScrapeJob, job_id)
                if job:
                    job.status = "failed"
                    job.completed_at = datetime.utcnow()
                    job.error_message = str(__import__("sys").exc_info()[1])
                    db.commit()
            except Exception:
                db.rollback()
            finally:
                db.close()

    # ------------------------------------------------------------------
    # Serialisation helper
    # ------------------------------------------------------------------

    @staticmethod
    def _job_to_dict(job: ScrapeJob) -> dict:
        return {
            "id": job.id,
            "source_id": job.source_id,
            "status": job.status,
            "questions_found": job.questions_found,
            "questions_saved": job.questions_saved,
            "error_message": job.error_message,
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
        }


# Module-level singleton
scraper_service = ScraperService()
