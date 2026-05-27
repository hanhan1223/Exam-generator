"""OCR result post-processing: text cleanup and section extraction.

Cleans up common OCR artifacts, merges broken lines, and identifies
section headings / structural elements in extracted text.
"""

from __future__ import annotations

import logging
import re

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------

# Common OCR misrecognitions for Chinese educational content
_OCR_CORRECTIONS: dict[str, str] = {
    "口口": "",
    "囗囗": "",
    "|": "一",  # vertical bar often misread as dash in Chinese context
    "  ": " ",
    "\t": " ",
    "\r": "",
}

# Patterns for noise removal
_NOISE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"[^\S\n]+"),  # collapse multiple whitespace (keep newlines)
    re.compile(r"\n{3,}"),    # collapse 3+ newlines to 2
    re.compile(r"^\s+", re.MULTILINE),  # leading whitespace on each line
]


def clean_ocr_text(text: str) -> str:
    """Clean up raw OCR output.

    Applies common fixes: removes OCR artifacts, merges broken lines,
    normalizes whitespace, and corrects frequent misrecognitions.

    Args:
        text: Raw OCR output string.

    Returns:
        Cleaned text string.
    """
    if not text or not text.strip():
        return ""

    result = text

    # 1. Apply character-level corrections
    for wrong, right in _OCR_CORRECTIONS.items():
        result = result.replace(wrong, right)

    # 2. Remove page numbers / headers / footers (simple heuristic)
    #    Lines that are just a number (page number)
    result = re.sub(r"^\s*\d{1,3}\s*$", "", result, flags=re.MULTILINE)

    # 3. Normalize whitespace
    for pattern in _NOISE_PATTERNS:
        result = pattern.sub(lambda m: _normalize_whitespace(m.group()), result)

    # 4. Merge lines that were likely broken by OCR
    #    (a line ending mid-word followed by a line starting with a word part)
    result = _merge_broken_lines(result)

    # 5. Remove duplicate blank lines
    result = re.sub(r"\n{3,}", "\n\n", result)

    return result.strip()


def _normalize_whitespace(match: str) -> str:
    """Collapse runs of spaces/tabs into a single space, preserving newlines."""
    if "\n" in match:
        return "\n"
    return " "


def _merge_broken_lines(text: str) -> str:
    """Merge lines that appear to be a single sentence broken across lines.

    Heuristics:
    - If a line does NOT end with sentence-ending punctuation and the next
      line does NOT start with a heading / list marker, merge them.
    - Sentence-ending punctuation: 。！？；：……
    """
    lines = text.split("\n")
    merged: list[str] = []

    i = 0
    while i < len(lines):
        current = lines[i].strip()

        if not current:
            merged.append("")
            i += 1
            continue

        # Check if we should merge with the next line
        while i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            if not next_line:
                break

            # Don't merge if current line ends with sentence-ending punctuation
            if current and current[-1] in "。！？；：……":
                break

            # Don't merge if next line looks like a heading or list item
            if re.match(r"^[一二三四五六七八九十]+[、.．]", next_line):
                break
            if re.match(r"^[\d]+[、.．)\s]", next_line):
                break
            if re.match(r"^[（(]\s*[\d一二三]", next_line):
                break

            # Merge
            current = current + next_line
            i += 1

        merged.append(current)
        i += 1

    return "\n".join(merged)


# ---------------------------------------------------------------------------
# Section extraction
# ---------------------------------------------------------------------------

# Heading / section patterns common in Chinese textbooks
_SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    # "一、" "二、" etc. (Chinese numeral sections)
    ("chapter", re.compile(r"^\s*([一二三四五六七八九十百]+)[、.．]\s*(.+)$")),
    # "1." "2." etc. numbered sections
    ("section", re.compile(r"^\s*(\d{1,2})[、.．)\s]\s*(.+)$")),
    # "（一）" "(一)" parenthesized Chinese numerals
    ("subsection", re.compile(r"^\s*[（(]([一二三四五六七八九十]+)[）)]\s*(.+)$")),
    # "第X章" "第X节" formal chapter/section markers
    ("chapter_marker", re.compile(r"^\s*(第[一二三四五六七八九十\d]+[章节课])\s*(.*)$")),
    # Lines that are entirely bold-like or short standalone lines (heuristic)
    ("heading", re.compile(r"^\s*([一-鿿]{2,20})\s*$")),
]


def extract_sections(text: str) -> list[dict]:
    """Identify sections and headings in the text.

    Scans each line against common Chinese textbook heading patterns
    and returns a structured list of detected sections.

    Args:
        text: Cleaned text (ideally the output of ``clean_ocr_text``).

    Returns:
        List of dicts, each with keys:
        - ``level``: section type ("chapter", "section", "subsection", "heading")
        - ``title``: the heading text
        - ``marker``: the leading marker (e.g. "一", "3", "第1章")
        - ``line_number``: 1-based line number where the heading was found
    """
    if not text or not text.strip():
        return []

    sections: list[dict] = []
    lines = text.split("\n")

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            continue

        for level, pattern in _SECTION_PATTERNS:
            m = pattern.match(stripped)
            if m:
                groups = m.groups()
                marker = groups[0] if groups else ""
                title = groups[1] if len(groups) > 1 else stripped

                # Avoid false positives: skip very short "headings" that
                # are likely just common words
                if level == "heading" and len(stripped) < 2:
                    continue

                sections.append(
                    {
                        "level": level,
                        "title": title.strip(),
                        "marker": marker,
                        "line_number": idx,
                    }
                )
                break  # first match wins for each line

    return sections
