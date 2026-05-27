"""LLM output parsing and validation for question generation.

Extracts structured question data from raw LLM responses, handling
markdown fences, extra text, and malformed JSON gracefully.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from pydantic import BaseModel, Field, field_validator

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pydantic validation models
# ---------------------------------------------------------------------------

VALID_QUESTION_TYPES = {
    "choice",
    "fill_blank",
    "true_false",
    "short_answer",
    "calculation",
    "application",
    "reading",
    "essay",
}

DIFFICULTY_LABELS = {
    1: "基础",
    2: "较易",
    3: "中等",
    4: "较难",
    5: "拓展",
}


class QuestionSchema(BaseModel):
    """Strict validation schema for a single generated question."""

    content: str = Field(..., min_length=1, description="题干内容")
    question_type: str = Field(..., description="题目类型")
    difficulty: int = Field(..., ge=1, le=5, description="难度等级 1-5")
    answer: str = Field(..., min_length=1, description="参考答案")
    options: list[str] | None = Field(default=None, description="选项列表（选择题）")
    explanation: str | None = Field(default=None, description="解题思路/解析")
    score_default: float = Field(default=0, ge=0, description="默认分值")
    knowledge_points: list[str] | None = Field(default=None, description="涉及的知识点名称")

    @field_validator("question_type")
    @classmethod
    def validate_question_type(cls, v: str) -> str:
        if v not in VALID_QUESTION_TYPES:
            raise ValueError(
                f"不支持的题目类型: {v}，支持的类型: {', '.join(sorted(VALID_QUESTION_TYPES))}"
            )
        return v

    @field_validator("content")
    @classmethod
    def strip_content(cls, v: str) -> str:
        return v.strip()

    @field_validator("answer")
    @classmethod
    def strip_answer(cls, v: str) -> str:
        return v.strip()

    @field_validator("options", mode="before")
    @classmethod
    def normalize_options(cls, v: Any) -> list[str] | None:
        if v is None:
            return None
        if isinstance(v, str):
            # Sometimes LLMs return options as a single string
            parts = re.split(r"[;；\n]", v)
            return [p.strip() for p in parts if p.strip()]
        if isinstance(v, list):
            return [str(item).strip() for item in v if str(item).strip()]
        return None


# ---------------------------------------------------------------------------
# JSON extraction helpers
# ---------------------------------------------------------------------------

# Matches ```json ... ``` or ``` ... ``` fences
_FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?\s*```", re.DOTALL)

# Matches a JSON array at top level (greedy, handles nested brackets)
_JSON_ARRAY_RE = re.compile(r"\[.*\]", re.DOTALL)


def _extract_json_text(raw: str) -> str:
    """Best-effort extraction of a JSON string from LLM output.

    Tries in order:
    1. Markdown fenced code block (```json ... ```)
    2. Raw JSON array `[ ... ]`
    3. The entire input stripped (last resort)
    """
    text = raw.strip()

    # 1. Try fenced blocks first
    fence_match = _FENCE_RE.search(text)
    if fence_match:
        candidate = fence_match.group(1).strip()
        if candidate.startswith("["):
            return candidate

    # 2. Try finding a top-level JSON array
    array_match = _JSON_ARRAY_RE.search(text)
    if array_match:
        return array_match.group(0)

    # 3. Fall back to full text
    return text


def _try_parse_json(text: str) -> Any | None:
    """Attempt to parse JSON, returning None on failure."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def parse_question_json(raw: str) -> list[dict]:
    """Parse a raw LLM response into a list of question dicts.

    Handles common LLM quirks:
    - Markdown code fences around JSON
    - Extra preamble/epilogue text around the JSON
    - Single object instead of array
    - Trailing commas (attempted fix)

    Returns:
        List of raw question dictionaries (not yet validated).

    Raises:
        ValueError: If no valid JSON can be extracted.
    """
    if not raw or not raw.strip():
        raise ValueError("LLM 返回内容为空")

    json_text = _extract_json_text(raw)

    # First attempt: direct parse
    parsed = _try_parse_json(json_text)

    # Second attempt: fix trailing commas (common LLM mistake)
    if parsed is None:
        fixed = re.sub(r",\s*([}\]])", r"\1", json_text)
        parsed = _try_parse_json(fixed)

    # Third attempt: fix unescaped newlines inside strings
    if parsed is None:
        # Replace literal newlines inside quoted strings
        fixed = json_text.replace("\n", "\\n")
        parsed = _try_parse_json(fixed)

    if parsed is None:
        logger.error("Failed to parse JSON from LLM output (first 500 chars): %s", raw[:500])
        raise ValueError("无法从 LLM 输出中解析有效 JSON")

    # Normalize: accept a single object as a one-element list
    if isinstance(parsed, dict):
        parsed = [parsed]

    if not isinstance(parsed, list):
        raise ValueError(f"期望 JSON 数组，实际得到 {type(parsed).__name__}")

    return parsed


def validate_question(q: dict) -> dict:
    """Validate and normalize a single question dict.

    Uses pydantic to enforce types, ranges, and required fields.
    Returns a cleaned dict ready for database insertion.

    Raises:
        ValueError: If the question fails validation.
    """
    try:
        validated = QuestionSchema.model_validate(q)
    except Exception as e:
        logger.warning("Question validation failed: %s | raw=%s", e, json.dumps(q, ensure_ascii=False)[:300])
        raise ValueError(f"题目验证失败: {e}") from e

    result = validated.model_dump()

    # Add default score if missing
    if result["score_default"] == 0:
        type_score_map = {
            "choice": 2.0,
            "fill_blank": 2.0,
            "true_false": 1.0,
            "short_answer": 5.0,
            "calculation": 5.0,
            "application": 8.0,
            "reading": 10.0,
            "essay": 15.0,
        }
        result["score_default"] = type_score_map.get(result["question_type"], 2.0)

    # Normalize options for choice questions
    if result["question_type"] == "choice" and result["options"]:
        # Ensure options have letter prefixes (A. B. C. D.)
        normalized = []
        for i, opt in enumerate(result["options"]):
            letter = chr(65 + i)  # A, B, C, ...
            stripped = opt.strip()
            # Remove existing prefix if present (e.g., "A. xxx" -> "xxx")
            if re.match(r"^[A-Da-d][.、)\s]", stripped):
                stripped = re.sub(r"^[A-Da-d][.、)\s]*", "", stripped).strip()
            normalized.append(f"{letter}. {stripped}")
        result["options"] = normalized

    return result


def validate_questions(raw_list: list[dict]) -> list[dict]:
    """Validate a list of question dicts, skipping invalid ones.

    Logs warnings for skipped questions instead of raising,
    so partial results can still be used.
    """
    validated = []
    for i, q in enumerate(raw_list):
        try:
            validated.append(validate_question(q))
        except ValueError as e:
            logger.warning("Skipping question %d: %s", i, e)
    return validated
