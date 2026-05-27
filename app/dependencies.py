from typing import Generator

from sqlalchemy.orm import Session

from app.database import get_db as _get_db


# ---------------------------------------------------------------------------
# Database session
# ---------------------------------------------------------------------------

def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a SQLAlchemy session."""
    yield from _get_db()


# ---------------------------------------------------------------------------
# AI services
# ---------------------------------------------------------------------------

_question_generator = None


def get_question_generator():
    """Return a singleton ``QuestionGenerator`` instance.

    The generator is created lazily so the app can start even if the AI
    configuration is not yet complete.
    """
    global _question_generator
    if _question_generator is None:
        from app.ai.question_generator import QuestionGenerator
        _question_generator = QuestionGenerator()
    return _question_generator
