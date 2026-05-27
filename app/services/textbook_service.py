"""Textbook processing pipeline.

Handles the full lifecycle of textbook PDF processing: page extraction,
direct text extraction (digital PDFs), OCR fallback (scanned PDFs),
and progress tracking via database updates.
"""

from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import settings
from app.models.textbook import Textbook, TextbookPage
from app.ocr.engine import ocr_engine
from app.ocr.postprocessor import clean_ocr_text
from app.ocr.preprocessor import pdf_page_to_image, preprocess_image

logger = logging.getLogger(__name__)

# Directory for intermediate OCR images
_OCR_IMAGES_DIR = "ocr_images"


class TextbookService:
    """Orchestrate textbook PDF processing with progress tracking.

    Usage::

        # From a FastAPI endpoint with BackgroundTasks
        background_tasks.add_task(textbook_service.process_textbook, textbook_id, db)

        # Poll progress
        progress = textbook_service.get_progress(textbook_id, db)
    """

    # ------------------------------------------------------------------
    # Main processing pipeline
    # ------------------------------------------------------------------

    async def process_textbook(self, textbook_id: int, db: Session) -> None:
        """Run the full textbook processing pipeline.

        Steps:
        1. Update textbook status to "processing"
        2. Open PDF and enumerate pages
        3. For each page: extract text directly (digital) or via OCR (scanned)
        4. Save results to textbook_pages table
        5. Mark textbook as "done" (or "error" on failure)

        Args:
            textbook_id: Database ID of the textbook to process.
            db: SQLAlchemy session (caller is responsible for lifecycle).
        """
        textbook = db.get(Textbook, textbook_id)
        if textbook is None:
            logger.error("Textbook %d not found", textbook_id)
            return

        pdf_path = Path(textbook.file_path)
        if not pdf_path.is_absolute():
            pdf_path = settings.upload_path / pdf_path
        pdf_path = pdf_path.resolve()

        if not pdf_path.exists():
            logger.error("Textbook PDF not found: %s", pdf_path)
            textbook.processing_status = "error"
            db.commit()
            return

        # Prepare image output directory
        image_dir = settings.upload_path / _OCR_IMAGES_DIR / str(textbook_id)
        image_dir.mkdir(parents=True, exist_ok=True)

        try:
            # Mark as processing
            textbook.processing_status = "processing"
            db.commit()

            import pdfplumber

            with pdfplumber.open(str(pdf_path)) as pdf_doc:
                total_pages = len(pdf_doc.pages)
                textbook.total_pages = total_pages
                db.commit()

                logger.info(
                    "Processing textbook '%s' (%d pages)", textbook.title, total_pages
                )

                for page_num in range(1, total_pages + 1):
                    self._process_single_page(
                        db=db,
                        textbook=textbook,
                        pdf_doc=pdf_doc,
                        pdf_path=str(pdf_path),
                        page_number=page_num,
                        image_dir=str(image_dir),
                    )

            textbook.processing_status = "done"
            db.commit()
            logger.info(
                "Textbook '%s' processing complete (%d pages)",
                textbook.title,
                total_pages,
            )

        except Exception:
            logger.exception(
                "Error processing textbook '%s' (id=%d)", textbook.title, textbook_id
            )
            textbook.processing_status = "error"
            db.commit()

    # ------------------------------------------------------------------
    # Single page processing
    # ------------------------------------------------------------------

    def _process_single_page(
        self,
        db: Session,
        textbook: Textbook,
        pdf_doc: object,
        pdf_path: str,
        page_number: int,
        image_dir: str,
    ) -> None:
        """Process a single PDF page: extract text or OCR it.

        Creates or updates the TextbookPage row in the database.
        """
        # Check if page record already exists
        existing = (
            db.query(TextbookPage)
            .filter(
                TextbookPage.textbook_id == textbook.id,
                TextbookPage.page_number == page_number,
            )
            .first()
        )

        page = existing or TextbookPage(
            textbook_id=textbook.id,
            page_number=page_number,
        )

        try:
            # 1. Try direct text extraction (works for digital PDFs)
            pdf_page = pdf_doc.pages[page_number - 1]
            raw_text = pdf_page.extract_text() or ""

            image_path: str | None = None

            # 2. If no text extracted, fall back to OCR (scanned PDF)
            if not raw_text.strip():
                logger.debug(
                    "Page %d: no digital text, attempting OCR", page_number
                )
                image_path = pdf_page_to_image(pdf_path, page_number, image_dir)

                # Preprocess for better OCR accuracy
                preprocessed_path = str(
                    Path(image_dir) / f"page_{page_number:04d}_preprocessed.png"
                )
                preprocess_image(image_path, preprocessed_path)

                # Run OCR
                raw_text = ocr_engine.recognize(preprocessed_path)
                image_path = preprocessed_path

            # 3. Clean up the text
            cleaned_text = clean_ocr_text(raw_text)

            # 4. Update the database record
            page.raw_text = raw_text
            page.image_path = image_path
            page.is_processed = bool(cleaned_text.strip())

            if existing is None:
                db.add(page)

            db.commit()
            logger.debug(
                "Page %d: extracted %d chars, processed=%s",
                page_number,
                len(cleaned_text),
                page.is_processed,
            )

        except Exception:
            logger.exception(
                "Error processing page %d of textbook '%s'",
                page_number,
                textbook.title,
            )
            page.raw_text = page.raw_text or ""
            page.is_processed = False
            if existing is None:
                db.add(page)
            db.commit()

    # ------------------------------------------------------------------
    # Progress tracking
    # ------------------------------------------------------------------

    def get_progress(self, textbook_id: int, db: Session) -> dict:
        """Return current processing progress for a textbook.

        Args:
            textbook_id: Database ID of the textbook.
            db: SQLAlchemy session.

        Returns:
            Dict with keys:
            - ``status``: current processing status string
            - ``total_pages``: total number of pages (or 0 if unknown)
            - ``processed_pages``: number of pages successfully processed
            - ``progress_percent``: 0-100 integer percentage
        """
        textbook = db.get(Textbook, textbook_id)
        if textbook is None:
            return {
                "status": "not_found",
                "total_pages": 0,
                "processed_pages": 0,
                "progress_percent": 0,
            }

        total = textbook.total_pages or 0
        processed = 0

        if total > 0:
            processed = (
                db.query(TextbookPage)
                .filter(
                    TextbookPage.textbook_id == textbook_id,
                    TextbookPage.is_processed.is_(True),
                )
                .count()
            )

        percent = int((processed / total) * 100) if total > 0 else 0

        return {
            "status": textbook.processing_status,
            "total_pages": total,
            "processed_pages": processed,
            "progress_percent": percent,
        }


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

textbook_service = TextbookService()
