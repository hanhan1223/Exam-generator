"""Question generation engine.

Uses Jinja2 prompt templates and the AI client to generate exam questions
with full validation and error recovery.
"""

from __future__ import annotations

import logging
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.ai.client import ai_client
from app.ai.parsers import (
    DIFFICULTY_LABELS,
    VALID_QUESTION_TYPES,
    parse_question_json,
    validate_questions,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Jinja2 environment (pointed at the prompts directory)
# ---------------------------------------------------------------------------

_PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

_jinja_env = Environment(
    loader=FileSystemLoader(str(_PROMPTS_DIR)),
    autoescape=select_autoescape([]),
    trim_blocks=True,
    lstrip_blocks=True,
)

# Maps question type codes to Chinese labels for the prompt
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

# Maps grade levels to Chinese grade names
_GRADE_NAMES: dict[int, str] = {
    1: "一年级",
    2: "二年级",
    3: "三年级",
    4: "四年级",
    5: "五年级",
    6: "六年级",
}

# Default score suggestions per question type
_DEFAULT_SCORES: dict[str, float] = {
    "choice": 2.0,
    "fill_blank": 2.0,
    "true_false": 1.0,
    "short_answer": 5.0,
    "calculation": 5.0,
    "application": 8.0,
    "reading": 10.0,
    "essay": 15.0,
}


class QuestionGenerator:
    """Generate exam questions using LLM with structured prompting.

    Usage::

        gen = QuestionGenerator()
        questions = await gen.generate_questions(
            subject="数学", grade=3, question_type="choice",
            difficulty=2, count=5,
            knowledge_points=["两位数乘法", "混合运算"],
        )
    """

    def __init__(self) -> None:
        self._template = _jinja_env.get_template("question_generation.txt")

    async def generate_questions(
        self,
        subject: str,
        grade: int,
        question_type: str,
        difficulty: int,
        count: int,
        knowledge_points: list[str] | None = None,
    ) -> list[dict]:
        """Generate a list of validated question dicts.

        Args:
            subject: Subject name, e.g. "数学", "语文", "英语".
            grade: Grade level 1-6.
            question_type: One of the supported types (choice, fill_blank, etc.).
            difficulty: Difficulty level 1-5.
            count: Number of questions to generate.
            knowledge_points: Optional list of knowledge point names to target.

        Returns:
            List of validated question dicts ready for database insertion.

        Raises:
            ValueError: If input parameters are invalid.
            RuntimeError: If AI generation fails completely.
        """
        # --- Validate inputs ---
        self._validate_inputs(subject, grade, question_type, difficulty, count)

        # --- Build prompt via Jinja2 ---
        prompt = self._render_prompt(
            subject=subject,
            grade=grade,
            question_type=question_type,
            difficulty=difficulty,
            count=count,
            knowledge_points=knowledge_points,
        )

        system_prompt = (
            "你是一位专业的小学教育出题专家。"
            "请严格按照要求的JSON格式输出试题，不要添加任何额外的文字说明或解释。"
            "输出必须是一个合法的JSON数组。"
        )

        # --- Call AI ---
        logger.info(
            "Generating %d questions: %s %s %s difficulty=%d",
            count,
            _GRADE_NAMES.get(grade, f"{grade}年级"),
            subject,
            _TYPE_LABELS.get(question_type, question_type),
            difficulty,
        )

        raw_response = await ai_client.generate(
            prompt=prompt,
            system=system_prompt,
        )

        logger.debug("Raw AI response (first 500 chars): %s", raw_response[:500])

        # --- Parse and validate ---
        raw_questions = parse_question_json(raw_response)
        validated = validate_questions(raw_questions)

        if not validated:
            raise RuntimeError("AI 生成的题目均未通过验证，请尝试调整参数后重试")

        logger.info("Successfully generated %d/%d valid questions", len(validated), count)

        # --- Fill in defaults for any missing fields ---
        for q in validated:
            q.setdefault("subject", subject)
            q.setdefault("grade", grade)
            q.setdefault("source", "ai")
            if q.get("score_default", 0) == 0:
                q["score_default"] = _DEFAULT_SCORES.get(question_type, 2.0)

        return validated

    # ------------------------------------------------------------------
    # Input validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_inputs(
        subject: str,
        grade: int,
        question_type: str,
        difficulty: int,
        count: int,
    ) -> None:
        if not subject or not subject.strip():
            raise ValueError("学科名称不能为空")
        if grade not in range(1, 7):
            raise ValueError(f"年级必须在 1-6 之间，当前值: {grade}")
        if question_type not in VALID_QUESTION_TYPES:
            raise ValueError(
                f"不支持的题目类型: {question_type}，"
                f"支持的类型: {', '.join(sorted(VALID_QUESTION_TYPES))}"
            )
        if difficulty not in range(1, 6):
            raise ValueError(f"难度等级必须在 1-5 之间，当前值: {difficulty}")
        if count < 1 or count > 20:
            raise ValueError(f"题目数量必须在 1-20 之间，当前值: {count}")

    # ------------------------------------------------------------------
    # Prompt rendering
    # ------------------------------------------------------------------

    def _render_prompt(
        self,
        subject: str,
        grade: int,
        question_type: str,
        difficulty: int,
        count: int,
        knowledge_points: list[str] | None,
    ) -> str:
        """Render the Jinja2 prompt template with the given parameters."""
        return self._template.render(
            subject=subject,
            grade=grade,
            grade_name=_GRADE_NAMES.get(grade, f"{grade}年级"),
            question_type=question_type,
            type_name=_TYPE_LABELS.get(question_type, question_type),
            difficulty=difficulty,
            difficulty_label=DIFFICULTY_LABELS.get(difficulty, "中等"),
            count=count,
            knowledge_points=knowledge_points,
        )


# ---------------------------------------------------------------------------
# Module-level convenience instance
# ---------------------------------------------------------------------------

question_generator = QuestionGenerator()
