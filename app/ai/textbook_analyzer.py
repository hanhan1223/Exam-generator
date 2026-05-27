"""AI-powered textbook content analysis and question generation.

Uses the AI client with Jinja2 prompt templates to analyze textbook pages,
extract knowledge points, and generate exam questions from textbook content.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.ai.client import ai_client

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Jinja2 environment
# ---------------------------------------------------------------------------

_PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

_jinja_env = Environment(
    loader=FileSystemLoader(str(_PROMPTS_DIR)),
    autoescape=select_autoescape([]),
    trim_blocks=True,
    lstrip_blocks=True,
)

# Grade-level mapping
_GRADE_NAMES: dict[int, str] = {
    1: "一年级",
    2: "二年级",
    3: "三年级",
    4: "四年级",
    5: "五年级",
    6: "六年级",
}

# Question type labels
_TYPE_LABELS: dict[str, str] = {
    "choice": "选择题",
    "fill_blank": "填空题",
    "true_false": "判断题",
    "short_answer": "简答题",
    "calculation": "计算题",
    "application": "应用题",
    "reading": "阅读理解",
    "essay": "作文",
}


class TextbookAnalyzer:
    """Analyze textbook content and generate questions using AI.

    Usage::

        analyzer = TextbookAnalyzer()

        # Analyze a single page
        analysis = await analyzer.analyze_page(
            text="...", subject="数学", grade=3
        )

        # Generate questions from textbook content
        questions = await analyzer.generate_from_textbook(
            pages=[...], subject="数学", grade=3,
            question_type="choice", count=5,
        )
    """

    def __init__(self) -> None:
        self._analysis_template = _jinja_env.get_template("textbook_analysis.txt")
        self._question_template = _jinja_env.get_template("question_from_textbook.txt")

    # ------------------------------------------------------------------
    # Page analysis
    # ------------------------------------------------------------------

    async def analyze_page(
        self,
        text: str,
        subject: str,
        grade: int,
    ) -> dict:
        """Analyze a single textbook page.

        Extracts knowledge points, key concepts, and learning objectives
        from the page text.

        Args:
            text: The cleaned text content of the page.
            subject: Subject name (e.g. "数学", "语文").
            grade: Grade level 1-6.

        Returns:
            Dict with keys:
            - ``knowledge_points``: list of knowledge point strings
            - ``key_concepts``: list of key concept strings
            - ``learning_objectives``: list of learning objective strings
            - ``page_summary``: brief summary of the page content
            - ``difficulty_level``: estimated difficulty 1-5

            Returns an empty structure on failure.
        """
        if not text or not text.strip():
            return self._empty_analysis()

        prompt = self._analysis_template.render(
            text=text,
            subject=subject,
            grade=grade,
            grade_name=_GRADE_NAMES.get(grade, f"{grade}年级"),
        )

        system_prompt = (
            "你是一位专业的小学教育课程分析专家。"
            "请严格按照要求的JSON格式输出分析结果，不要添加任何额外的文字说明。"
            "输出必须是一个合法的JSON对象。"
        )

        try:
            raw_response = await ai_client.generate(prompt=prompt, system=system_prompt)
            return self._parse_analysis_response(raw_response)
        except Exception:
            logger.exception("Failed to analyze textbook page")
            return self._empty_analysis()

    # ------------------------------------------------------------------
    # Question generation from textbook
    # ------------------------------------------------------------------

    async def generate_from_textbook(
        self,
        pages: list[dict],
        subject: str,
        grade: int,
        question_type: str,
        count: int,
    ) -> list[dict]:
        """Generate exam questions based on textbook content.

        Args:
            pages: List of page dicts, each with ``page_number`` and ``text``.
            subject: Subject name (e.g. "数学", "语文").
            grade: Grade level 1-6.
            question_type: Question type code (e.g. "choice", "fill_blank").
            count: Number of questions to generate.

        Returns:
            List of question dicts with keys: ``content``, ``question_type``,
            ``difficulty``, ``options``, ``answer``, ``explanation``,
            ``knowledge_points``, ``score_default``.

            Returns an empty list on failure.
        """
        if not pages:
            logger.warning("No pages provided for question generation")
            return []

        # Combine page texts with page references
        combined_text = self._build_page_context(pages)

        prompt = self._question_template.render(
            text=combined_text,
            subject=subject,
            grade=grade,
            grade_name=_GRADE_NAMES.get(grade, f"{grade}年级"),
            question_type=question_type,
            type_name=_TYPE_LABELS.get(question_type, question_type),
            count=count,
            page_count=len(pages),
        )

        system_prompt = (
            "你是一位专业的小学教育出题专家，擅长根据教材内容出题。"
            "请严格按照要求的JSON格式输出试题，不要添加任何额外的文字说明或解释。"
            "输出必须是一个合法的JSON数组。"
        )

        try:
            raw_response = await ai_client.generate(prompt=prompt, system=system_prompt)
            questions = self._parse_questions_response(raw_response)

            # Enrich with metadata
            for q in questions:
                q.setdefault("subject", subject)
                q.setdefault("grade", grade)
                q.setdefault("source", "textbook")

            logger.info(
                "Generated %d questions from %d textbook pages",
                len(questions),
                len(pages),
            )
            return questions

        except Exception:
            logger.exception("Failed to generate questions from textbook")
            return []

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _build_page_context(pages: list[dict]) -> str:
        """Combine page texts into a single context string with page refs."""
        parts: list[str] = []
        for page in pages:
            num = page.get("page_number", "?")
            text = page.get("text", "").strip()
            if text:
                parts.append(f"【第{num}页】\n{text}")
        return "\n\n".join(parts)

    @staticmethod
    def _parse_analysis_response(raw: str) -> dict:
        """Parse the AI response for page analysis into a structured dict."""
        try:
            parsed = _extract_json(raw)
            if isinstance(parsed, dict):
                return {
                    "knowledge_points": parsed.get("knowledge_points", []),
                    "key_concepts": parsed.get("key_concepts", []),
                    "learning_objectives": parsed.get("learning_objectives", []),
                    "page_summary": parsed.get("page_summary", ""),
                    "difficulty_level": parsed.get("difficulty_level", 3),
                }
        except Exception:
            logger.warning("Failed to parse analysis response (first 300 chars): %s", raw[:300])

        return {
            "knowledge_points": [],
            "key_concepts": [],
            "learning_objectives": [],
            "page_summary": raw[:200] if raw else "",
            "difficulty_level": 3,
        }

    @staticmethod
    def _parse_questions_response(raw: str) -> list[dict]:
        """Parse the AI response for question generation."""
        try:
            parsed = _extract_json(raw)
            if isinstance(parsed, list):
                return [q for q in parsed if isinstance(q, dict)]
            if isinstance(parsed, dict):
                return [parsed]
        except Exception:
            logger.warning("Failed to parse questions response (first 300 chars): %s", raw[:300])

        return []

    @staticmethod
    def _empty_analysis() -> dict:
        """Return a default empty analysis structure."""
        return {
            "knowledge_points": [],
            "key_concepts": [],
            "learning_objectives": [],
            "page_summary": "",
            "difficulty_level": 3,
        }


# ---------------------------------------------------------------------------
# JSON extraction helper (mirrors parsers.py logic)
# ---------------------------------------------------------------------------

import re

_FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?\s*```", re.DOTALL)
_JSON_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)
_JSON_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


def _extract_json(raw: str) -> dict | list | None:
    """Best-effort extraction of JSON from LLM output."""
    text = raw.strip()

    # Try fenced code block
    fence_match = _FENCE_RE.search(text)
    if fence_match:
        candidate = fence_match.group(1).strip()
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    # Try finding a JSON array
    array_match = _JSON_ARRAY_RE.search(text)
    if array_match:
        try:
            return json.loads(array_match.group(0))
        except json.JSONDecodeError:
            pass

    # Try finding a JSON object
    obj_match = _JSON_OBJECT_RE.search(text)
    if obj_match:
        try:
            return json.loads(obj_match.group(0))
        except json.JSONDecodeError:
            pass

    # Try the whole thing
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

textbook_analyzer = TextbookAnalyzer()
