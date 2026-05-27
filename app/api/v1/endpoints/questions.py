"""Question API endpoints."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_question_generator
from app.models.knowledge_point import KnowledgePoint
from app.models.question import Question
from app.models.subject import Grade, Subject
from app.schemas.common import ApiResponse, PageResult
from app.schemas.question import (
    QuestionCreate,
    QuestionFilter,
    QuestionGenerateRequest,
    QuestionResponse,
    QuestionUpdate,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# AI generation
# ---------------------------------------------------------------------------

@router.post("/generate", response_model=ApiResponse)
async def generate_questions(
    body: QuestionGenerateRequest,
    db: Session = Depends(get_db),
    generator=Depends(get_question_generator),
):
    """Use AI to generate questions and persist them to the database."""
    # Validate subject and grade exist
    subject = db.get(Subject, body.subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    grade = db.get(Grade, body.grade_id)
    if not grade:
        raise HTTPException(status_code=404, detail="Grade not found")

    # Call the AI generator
    try:
        raw_questions = await generator.generate_questions(
            subject=subject.name,
            grade=grade.level,
            question_type=body.question_type,
            difficulty=body.difficulty,
            count=body.count,
            knowledge_points=body.knowledge_points or None,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"AI generation failed: {exc}",
        )

    # Persist generated questions
    created: list[dict] = []
    for raw in raw_questions:
        q = Question(
            subject_id=body.subject_id,
            grade_id=body.grade_id,
            question_type=raw.get("question_type", body.question_type),
            difficulty=raw.get("difficulty", body.difficulty),
            content=raw["content"],
            options=json.dumps(raw["options"]) if raw.get("options") else None,
            answer=raw["answer"],
            explanation=raw.get("explanation"),
            source="ai",
            score_default=raw.get("score_default", 0),
        )
        db.add(q)
        db.flush()
        created.append(QuestionResponse.model_validate(q).model_dump())

    db.commit()
    return ApiResponse(
        success=True,
        message=f"Generated {len(created)} questions",
        data=created,
    )


# ---------------------------------------------------------------------------
# List / search
# ---------------------------------------------------------------------------

@router.get("", response_model=ApiResponse)
async def list_questions(
    subject_id: Optional[int] = Query(None),
    grade_id: Optional[int] = Query(None),
    question_type: Optional[str] = Query(None),
    difficulty: Optional[int] = Query(None, ge=1, le=5),
    source: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List questions with optional filters and pagination."""
    query = db.query(Question).options(joinedload(Question.knowledge_points))

    if subject_id is not None:
        query = query.filter(Question.subject_id == subject_id)
    if grade_id is not None:
        query = query.filter(Question.grade_id == grade_id)
    if question_type is not None:
        query = query.filter(Question.question_type == question_type)
    if difficulty is not None:
        query = query.filter(Question.difficulty == difficulty)
    if source is not None:
        query = query.filter(Question.source == source)
    if keyword:
        pattern = f"%{keyword}%"
        query = query.filter(
            or_(
                Question.content.like(pattern),
                Question.answer.like(pattern),
                Question.explanation.like(pattern),
            )
        )

    total = query.count()
    items = (
        query.order_by(Question.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return ApiResponse(
        data=PageResult(
            items=[QuestionResponse.model_validate(q).model_dump() for q in items],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


# ---------------------------------------------------------------------------
# Single item
# ---------------------------------------------------------------------------

@router.get("/{question_id}", response_model=ApiResponse)
async def get_question(
    question_id: int,
    db: Session = Depends(get_db),
):
    """Get a single question by id."""
    q = (
        db.query(Question)
        .options(joinedload(Question.knowledge_points))
        .filter(Question.id == question_id)
        .first()
    )
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")
    return ApiResponse(data=QuestionResponse.model_validate(q).model_dump())


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

@router.post("", response_model=ApiResponse)
async def create_question(
    body: QuestionCreate,
    db: Session = Depends(get_db),
):
    """Manually create a question."""
    # Validate references
    if not db.get(Subject, body.subject_id):
        raise HTTPException(status_code=404, detail="Subject not found")
    if not db.get(Grade, body.grade_id):
        raise HTTPException(status_code=404, detail="Grade not found")

    q = Question(
        subject_id=body.subject_id,
        grade_id=body.grade_id,
        question_type=body.question_type,
        difficulty=body.difficulty,
        content=body.content,
        options=json.dumps(body.options) if isinstance(body.options, (list, dict)) else body.options,
        answer=body.answer,
        explanation=body.explanation,
        score_default=body.score_default,
        source="manual",
    )

    # Attach knowledge points
    if body.knowledge_point_ids:
        kps = db.query(KnowledgePoint).filter(KnowledgePoint.id.in_(body.knowledge_point_ids)).all()
        q.knowledge_points = kps

    db.add(q)
    db.commit()
    db.refresh(q)
    return ApiResponse(
        success=True,
        message="Question created",
        data=QuestionResponse.model_validate(q).model_dump(),
    )


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------

@router.put("/{question_id}", response_model=ApiResponse)
async def update_question(
    question_id: int,
    body: QuestionUpdate,
    db: Session = Depends(get_db),
):
    """Update an existing question."""
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    update_data = body.model_dump(exclude_unset=True)

    # Handle knowledge_point_ids separately
    kp_ids = update_data.pop("knowledge_point_ids", None)

    for field, value in update_data.items():
        if field == "options" and isinstance(value, (list, dict)):
            value = json.dumps(value)
        setattr(q, field, value)

    if kp_ids is not None:
        kps = db.query(KnowledgePoint).filter(KnowledgePoint.id.in_(kp_ids)).all()
        q.knowledge_points = kps

    db.commit()
    db.refresh(q)
    return ApiResponse(
        success=True,
        message="Question updated",
        data=QuestionResponse.model_validate(q).model_dump(),
    )


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

@router.delete("/{question_id}", response_model=ApiResponse)
async def delete_question(
    question_id: int,
    db: Session = Depends(get_db),
):
    """Delete a question."""
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    db.delete(q)
    db.commit()
    return ApiResponse(success=True, message="Question deleted")
