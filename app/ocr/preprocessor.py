"""Image preprocessing utilities for improving OCR accuracy.

Provides functions for enhancing scanned images (grayscale, contrast,
sharpening, deskewing) and converting PDF pages to images via pdfplumber.
"""

from __future__ import annotations

import logging
import math
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

logger = logging.getLogger(__name__)


def preprocess_image(image_path: str, output_path: str) -> str:
    """Enhance an image for better OCR recognition.

    Pipeline: grayscale -> contrast -> sharpen -> deskew -> save.

    Args:
        image_path: Path to the source image.
        output_path: Path where the enhanced image will be saved.

    Returns:
        The output_path on success.

    Raises:
        FileNotFoundError: If the source image does not exist.
        PIL.UnidentifiedImageError: If the file is not a valid image.
    """
    src = Path(image_path)
    if not src.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")

    img = Image.open(src)

    # 1. Convert to grayscale
    img = ImageOps.grayscale(img)

    # 2. Increase contrast (factor 1.5x)
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(1.5)

    # 3. Sharpen
    img = img.filter(ImageFilter.SHARPEN)

    # 4. Deskew
    img = _deskew(img)

    # 5. Save
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out))
    logger.debug("Preprocessed image saved: %s", output_path)
    return str(out)


def _deskew(image: Image.Image) -> Image.Image:
    """Attempt to correct skew in a scanned image.

    Uses a simple projection-profile method to estimate the skew angle,
    then rotates the image. Skips correction for very small angles.

    Args:
        image: Grayscale PIL Image.

    Returns:
        De-skewed image (or the original if skew is negligible).
    """
    import numpy as np

    img_array = np.array(image)

    # Binarise: anything below median brightness is "ink"
    threshold = np.median(img_array)
    binary = img_array < threshold

    # Try angles from -5 to +5 degrees in 0.5-degree steps
    best_angle = 0.0
    best_score = 0.0

    for angle_deg in [x * 0.5 for x in range(-10, 11)]:
        angle_rad = math.radians(angle_deg)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)

        # Project each row onto a horizontal line and measure variance
        h, w = binary.shape
        scores: list[int] = []
        for y in range(h):
            row_sum = 0
            for x in range(w):
                if binary[y, x]:
                    row_sum += 1
            scores.append(row_sum)

        variance = float(np.var(scores))
        if variance > best_score:
            best_score = variance
            best_angle = angle_deg

    # Only correct if the angle is meaningful (> 0.5 degrees)
    if abs(best_angle) > 0.5:
        logger.debug("Deskewing by %.1f degrees", best_angle)
        return image.rotate(-best_angle, expand=True, fillcolor=255)

    return image


def pdf_page_to_image(pdf_path: str, page_number: int, output_dir: str) -> str:
    """Convert a single PDF page to a PNG image.

    Uses ``pdfplumber`` to render the page at 200 DPI.

    Args:
        pdf_path: Path to the PDF file.
        page_number: 1-based page number.
        output_dir: Directory where the image will be saved.

    Returns:
        Path to the generated PNG image.

    Raises:
        FileNotFoundError: If the PDF file does not exist.
        IndexError: If page_number is out of range.
    """
    import pdfplumber

    pdf = Path(pdf_path)
    if not pdf.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with pdfplumber.open(str(pdf)) as pdf_doc:
        total = len(pdf_doc.pages)
        if page_number < 1 or page_number > total:
            raise IndexError(
                f"Page {page_number} out of range (PDF has {total} pages)"
            )

        page = pdf_doc.pages[page_number - 1]  # pdfplumber uses 0-based index

        # Render page to image at 200 DPI for good OCR quality
        img = page.to_image(resolution=200)
        output_path = out_dir / f"page_{page_number:04d}.png"
        img.save(str(output_path), format="PNG")

    logger.debug("PDF page %d -> image: %s", page_number, output_path)
    return str(output_path)
