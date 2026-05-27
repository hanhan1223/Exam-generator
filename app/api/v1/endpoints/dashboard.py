from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.paper import Paper, PaperQuestion
from app.models.question import Question
from app.models.subject import Grade, Subject

router = APIRouter()


@router.get("/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    """Return aggregate statistics for the dashboard."""

    total_questions = db.scalar(func.count(Question.id)) or 0
    total_papers = db.scalar(func.count(Paper.id)) or 0

    # Questions grouped by subject
    questions_by_subject = (
        db.query(Subject.name, func.count(Question.id))
        .join(Question, Question.subject_id == Subject.id)
        .group_by(Subject.name)
        .all()
    )

    # Questions grouped by grade
    questions_by_grade = (
        db.query(Grade.name, func.count(Question.id))
        .join(Question, Question.grade_id == Grade.id)
        .group_by(Grade.name)
        .all()
    )

    # Questions grouped by type
    questions_by_type = (
        db.query(Question.question_type, func.count(Question.id))
        .group_by(Question.question_type)
        .all()
    )

    # Papers grouped by subject
    papers_by_subject = (
        db.query(Subject.name, func.count(Paper.id))
        .join(Paper, Paper.subject_id == Subject.id)
        .group_by(Subject.name)
        .all()
    )

    return {
        "total_questions": total_questions,
        "total_papers": total_papers,
        "questions_by_subject": {name: count for name, count in questions_by_subject},
        "questions_by_grade": {name: count for name, count in questions_by_grade},
        "questions_by_type": {name: count for name, count in questions_by_type},
        "papers_by_subject": {name: count for name, count in papers_by_subject},
    }
