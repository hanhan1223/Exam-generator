"""AI module -- intelligent question generation for the exam system.

Public API
----------
- ``ai_client``: Singleton :class:`AIClient` for making AI calls.
- ``question_generator``: Singleton :class:`QuestionGenerator` for generating questions.
- ``parse_question_json``: Extract question dicts from raw LLM output.
- ``validate_question`` / ``validate_questions``: Validate question data.
"""

from app.ai.client import AIClient, ai_client
from app.ai.parsers import parse_question_json, validate_question, validate_questions
from app.ai.question_generator import QuestionGenerator, question_generator
from app.ai.textbook_analyzer import TextbookAnalyzer, textbook_analyzer

__all__ = [
    "AIClient",
    "ai_client",
    "QuestionGenerator",
    "question_generator",
    "TextbookAnalyzer",
    "textbook_analyzer",
    "parse_question_json",
    "validate_question",
    "validate_questions",
]
