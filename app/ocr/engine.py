"""PaddleOCR wrapper with lazy initialization.

Provides a unified OCR interface that gracefully handles PaddleOCR not
being installed. The heavy PaddleOCR model is only loaded on first use.
"""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class OCREngine:
    """Lazy-loading PaddleOCR engine for Chinese text recognition.

    Usage::

        engine = OCREngine()
        text = engine.recognize("page_image.png")
        texts = engine.recognize_batch(["page1.png", "page2.png"])
    """

    def __init__(self) -> None:
        self._ocr = None
        self._initialized = False
        self._available: bool | None = None

    def _ensure_initialized(self) -> bool:
        """Lazily initialize PaddleOCR on first use.

        Returns True if PaddleOCR is available, False otherwise.
        """
        if self._initialized:
            return self._available is True

        self._initialized = True
        try:
            from paddleocr import PaddleOCR  # type: ignore[import-untyped]

            self._ocr = PaddleOCR(use_angle_cls=True, lang="ch", show_log=False)
            self._available = True
            logger.info("PaddleOCR engine initialized successfully (lang=ch)")
        except ImportError:
            logger.warning(
                "PaddleOCR is not installed. OCR functionality is disabled. "
                "Install it with: pip install paddleocr paddlepaddle"
            )
            self._available = False
        except Exception:
            logger.exception("Failed to initialize PaddleOCR engine")
            self._available = False

        return self._available is True

    @property
    def is_available(self) -> bool:
        """Check whether PaddleOCR is installed and ready."""
        return self._ensure_initialized()

    def recognize(self, image_path: str) -> str:
        """Run OCR on a single image and return the extracted text.

        Args:
            image_path: Path to the image file.

        Returns:
            Extracted text as a single string, or an error message if
            PaddleOCR is unavailable / recognition fails.
        """
        if not self._ensure_initialized():
            return "[OCR不可用：请安装 PaddleOCR]"

        path = Path(image_path)
        if not path.exists():
            logger.error("Image file not found: %s", image_path)
            return f"[OCR错误：文件不存在 - {image_path}]"

        try:
            result = self._ocr.ocr(str(path), cls=True)
            if result is None or not result or not result[0]:
                logger.warning("No text detected in image: %s", image_path)
                return ""

            # result is a list of pages; each page is a list of line tuples:
            #   [box_coordinates, (text, confidence)]
            lines: list[str] = []
            for line_info in result[0]:
                text = line_info[1][0]
                lines.append(text)

            return "\n".join(lines)

        except Exception:
            logger.exception("OCR recognition failed for image: %s", image_path)
            return f"[OCR识别失败：{image_path}]"

    def recognize_batch(self, image_paths: list[str]) -> list[str]:
        """Run OCR on multiple images.

        Args:
            image_paths: List of paths to image files.

        Returns:
            List of extracted text strings, one per image. The order
            matches the input list.
        """
        if not self._ensure_initialized():
            return ["[OCR不可用：请安装 PaddleOCR]"] * len(image_paths)

        results: list[str] = []
        for img_path in image_paths:
            results.append(self.recognize(img_path))
        return results


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

ocr_engine = OCREngine()
