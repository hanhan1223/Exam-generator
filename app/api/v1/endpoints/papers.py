"""Paper API endpoints."""

import json
import os
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.database import get_db
from app.dependencies import get_question_generator
from app.models.paper import Paper, PaperQuestion
from app.models.question import Question
from app.models.subject import Grade, Subject
from app.schemas.common import ApiResponse, PageResult
from app.schemas.paper import (
    PaperCreate,
    PaperGenerateRequest,
    PaperQuestionResponse,
    PaperResponse,
    PaperUpdate,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# AI generation
# ---------------------------------------------------------------------------

@router.post("/generate", response_model=ApiResponse)
async def generate_paper(
    body: PaperGenerateRequest,
    db: Session = Depends(get_db),
    generator=Depends(get_question_generator),
):
    """Auto-generate a complete paper using AI for each question spec."""
    # Validate references
    subject = db.get(Subject, body.subject_id)
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    grade = db.get(Grade, body.grade_id)
    if not grade:
        raise HTTPException(status_code=404, detail="Grade not found")

    # Derive default title
    title = body.title or f"{grade.name}{subject.name}{body.paper_type}试卷"

    # Calculate total score from specs
    total_score = sum(s.score_each * s.count for s in body.question_specs)

    # Create the paper shell
    paper = Paper(
        title=title,
        subject_id=body.subject_id,
        grade_id=body.grade_id,
        paper_type=body.paper_type,
        total_score=total_score,
        duration_min=body.duration_min,
        format=body.format,
        status="draft",
    )
    db.add(paper)
    db.flush()

    sort_order = 0
    all_questions: list[dict] = []

    for spec in body.question_specs:
        try:
            raw_questions = await generator.generate_questions(
                subject=subject.name,
                grade=grade.level,
                question_type=spec.question_type,
                difficulty=spec.difficulty,
                count=spec.count,
            )
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"AI generation failed for {spec.question_type}: {exc}",
            )

        section_name = spec.question_type

        for raw in raw_questions[: spec.count]:
            # Persist each question
            q = Question(
                subject_id=body.subject_id,
                grade_id=body.grade_id,
                question_type=raw.get("question_type", spec.question_type),
                difficulty=raw.get("difficulty", spec.difficulty),
                content=raw["content"],
                options=json.dumps(raw["options"]) if raw.get("options") else None,
                answer=raw["answer"],
                explanation=raw.get("explanation"),
                source="ai",
                score_default=spec.score_each,
            )
            db.add(q)
            db.flush()

            # Link to paper
            pq = PaperQuestion(
                paper_id=paper.id,
                question_id=q.id,
                section_name=section_name,
                sort_order=sort_order,
                score=spec.score_each,
            )
            db.add(pq)
            sort_order += 1
            all_questions.append(
                {
                    "question_id": q.id,
                    "content": q.content,
                    "section_name": section_name,
                    "sort_order": pq.sort_order,
                    "score": pq.score,
                }
            )

    db.commit()
    db.refresh(paper)

    return ApiResponse(
        success=True,
        message=f"Paper generated with {len(all_questions)} questions",
        data={
            "paper_id": paper.id,
            "title": paper.title,
            "total_score": paper.total_score,
            "question_count": len(all_questions),
        },
    )


# ---------------------------------------------------------------------------
# List / search
# ---------------------------------------------------------------------------

@router.get("", response_model=ApiResponse)
async def list_papers(
    subject_id: Optional[int] = Query(None),
    grade_id: Optional[int] = Query(None),
    paper_type: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """List papers with optional filters."""
    query = db.query(Paper)

    if subject_id is not None:
        query = query.filter(Paper.subject_id == subject_id)
    if grade_id is not None:
        query = query.filter(Paper.grade_id == grade_id)
    if paper_type is not None:
        query = query.filter(Paper.paper_type == paper_type)
    if status is not None:
        query = query.filter(Paper.status == status)
    if keyword:
        query = query.filter(Paper.title.like(f"%{keyword}%"))

    total = query.count()
    items = (
        query.order_by(Paper.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return ApiResponse(
        data=PageResult(
            items=[_paper_brief(p) for p in items],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


# ---------------------------------------------------------------------------
# Single item
# ---------------------------------------------------------------------------

@router.get("/{paper_id}", response_model=ApiResponse)
async def get_paper(
    paper_id: int,
    db: Session = Depends(get_db),
):
    """Get a paper with its questions (including question details)."""
    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.paper_questions).joinedload(PaperQuestion.question)
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return ApiResponse(data=PaperResponse.model_validate(paper).model_dump())


# ---------------------------------------------------------------------------
# Create manually
# ---------------------------------------------------------------------------

@router.post("", response_model=ApiResponse)
async def create_paper(
    body: PaperCreate,
    db: Session = Depends(get_db),
):
    """Manually create a paper by selecting existing questions."""
    if not db.get(Subject, body.subject_id):
        raise HTTPException(status_code=404, detail="Subject not found")
    if not db.get(Grade, body.grade_id):
        raise HTTPException(status_code=404, detail="Grade not found")

    paper = Paper(
        title=body.title,
        subject_id=body.subject_id,
        grade_id=body.grade_id,
        paper_type=body.paper_type,
        total_score=body.total_score,
        duration_min=body.duration_min,
        format=body.format,
        instructions=body.instructions,
        status="draft",
    )
    db.add(paper)
    db.flush()

    for pq_data in body.questions:
        if not db.get(Question, pq_data.question_id):
            raise HTTPException(
                status_code=404,
                detail=f"Question {pq_data.question_id} not found",
            )
        pq = PaperQuestion(
            paper_id=paper.id,
            question_id=pq_data.question_id,
            section_name=pq_data.section_name,
            sort_order=pq_data.sort_order,
            score=pq_data.score,
        )
        db.add(pq)

    db.commit()
    db.refresh(paper)
    return ApiResponse(
        success=True,
        message="Paper created",
        data=_paper_brief(paper),
    )


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------

@router.put("/{paper_id}", response_model=ApiResponse)
async def update_paper(
    paper_id: int,
    body: PaperUpdate,
    db: Session = Depends(get_db),
):
    """Update paper metadata (not the question list)."""
    paper = db.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(paper, field, value)

    db.commit()
    db.refresh(paper)
    return ApiResponse(
        success=True,
        message="Paper updated",
        data=_paper_brief(paper),
    )


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

@router.delete("/{paper_id}", response_model=ApiResponse)
async def delete_paper(
    paper_id: int,
    db: Session = Depends(get_db),
):
    """Delete a paper and its question links."""
    paper = db.get(Paper, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    db.delete(paper)
    db.commit()
    return ApiResponse(success=True, message="Paper deleted")


# ---------------------------------------------------------------------------
# Export
# ---------------------------------------------------------------------------

@router.get("/{paper_id}/export/{format}")
async def export_paper(
    paper_id: int,
    format: str,
    db: Session = Depends(get_db),
):
    """Export a paper to the requested format (docx, pdf, markdown).

    For now this generates a simple Markdown file.  Full DOCX/PDF exporters
    will be wired up in ``app/exporters/`` later.
    """
    paper = (
        db.query(Paper)
        .options(
            joinedload(Paper.paper_questions).joinedload(PaperQuestion.question)
        )
        .filter(Paper.id == paper_id)
        .first()
    )
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")

    supported = {"docx", "pdf", "markdown"}
    if format not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format '{format}'. Choose from: {supported}",
        )

    # Build questions list for the exporter
    questions_for_export = []
    for pq in sorted(paper.paper_questions, key=lambda x: x.sort_order):
        q = pq.question
        questions_for_export.append({
            "content": q.content,
            "options": q.options,
            "answer": q.answer,
            "explanation": q.explanation or "",
            "question_type": q.question_type,
            "section_name": pq.section_name,
            "score": pq.score,
            "sort_order": pq.sort_order,
        })

    # Use the exporter factory
    from app.exporters.base import ExporterFactory

    try:
        exporter = ExporterFactory.create(format)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {format}")

    export_dir = settings.export_path / format
    filepath = exporter.export(paper, questions_for_export, export_dir)

    media_types = {
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "pdf": "application/pdf",
        "markdown": "text/markdown",
    }

    return FileResponse(
        path=str(filepath),
        filename=filepath.name,
        media_type=media_types.get(format, "application/octet-stream"),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _paper_brief(paper: Paper) -> dict:
    """Return a compact dict for list views (no nested questions)."""
    return {
        "id": paper.id,
        "title": paper.title,
        "subject_id": paper.subject_id,
        "grade_id": paper.grade_id,
        "paper_type": paper.paper_type,
        "total_score": paper.total_score,
        "duration_min": paper.duration_min,
        "format": paper.format,
        "status": paper.status,
        "created_at": paper.created_at,
        "question_count": len(paper.paper_questions) if paper.paper_questions else 0,
    }
