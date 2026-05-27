"""Textbook API endpoints."""

import asyncio
import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.subject import Grade, Subject
from app.models.textbook import Textbook, TextbookPage
from app.schemas.common import ApiResponse, PageResult
from app.schemas.textbook import (
    TextbookCreate,
    TextbookDetailResponse,
    TextbookPageResponse,
    TextbookResponse,
)
from app.services.textbook_service import textbook_service

router = APIRouter()


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------

@router.post("/upload", response_model=ApiResponse)
async def upload_textbook(
    background_tasks: BackgroundTasks,
    title: str = Form(...),
    subject_id: int = Form(...),
    grade_id: int = Form(...),
    publisher: str = Form(None),
    edition: str = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Upload a PDF textbook file and create the database record."""
    # Validate subject & grade
    if not db.get(Subject, subject_id):
        raise HTTPException(status_code=404, detail="Subject not found")
    if not db.get(Grade, grade_id):
        raise HTTPException(status_code=404, detail="Grade not found")

    # Validate file type
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    # Save file with unique name
    upload_dir = settings.upload_path / "textbooks"
    upload_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{file.filename}"
    dest = upload_dir / unique_name

    content = await file.read()
    dest.write_bytes(content)

    # Create DB record
    textbook = Textbook(
        title=title,
        subject_id=subject_id,
        grade_id=grade_id,
        publisher=publisher,
        edition=edition,
        file_path=str(dest),
        processing_status="pending",
    )
    db.add(textbook)
    db.commit()
    db.refresh(textbook)

    return ApiResponse(
        success=True,
        message="Textbook uploaded successfully",
        data=TextbookResponse.model_validate(textbook).model_dump(),
    )


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------

@router.get("", response_model=ApiResponse)
async def list_textbooks(
    subject_id: int | None = None,
    grade_id: int | None = None,
    page: int = 1,
    page_size: int = 20,
    db: Session = Depends(get_db),
):
    """List textbooks with optional filters and pagination."""
    query = db.query(Textbook)

    if subject_id is not None:
        query = query.filter(Textbook.subject_id == subject_id)
    if grade_id is not None:
        query = query.filter(Textbook.grade_id == grade_id)

    total = query.count()
    items = (
        query.order_by(Textbook.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return ApiResponse(
        data=PageResult(
            items=[TextbookResponse.model_validate(t).model_dump() for t in items],
            total=total,
            page=page,
            page_size=page_size,
        )
    )


# ---------------------------------------------------------------------------
# Get single textbook
# ---------------------------------------------------------------------------

@router.get("/{textbook_id}", response_model=ApiResponse)
async def get_textbook(
    textbook_id: int,
    db: Session = Depends(get_db),
):
    """Get a textbook with its page details."""
    textbook = db.get(Textbook, textbook_id)
    if not textbook:
        raise HTTPException(status_code=404, detail="Textbook not found")

    return ApiResponse(
        data=TextbookDetailResponse.model_validate(textbook).model_dump()
    )


# ---------------------------------------------------------------------------
# Start processing
# ---------------------------------------------------------------------------

@router.post("/{textbook_id}/process", response_model=ApiResponse)
async def process_textbook(
    textbook_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """Start the textbook processing pipeline in the background."""
    textbook = db.get(Textbook, textbook_id)
    if not textbook:
        raise HTTPException(status_code=404, detail="Textbook not found")

    if textbook.processing_status == "processing":
        raise HTTPException(status_code=409, detail="Textbook is already being processed")

    # Reset status if re-processing
    textbook.processing_status = "pending"
    db.commit()

    # Launch background processing
    background_tasks.add_task(_run_processing, textbook_id)

    return ApiResponse(
        success=True,
        message="Processing started",
        data={"textbook_id": textbook_id, "status": "pending"},
    )


async def _run_processing(textbook_id: int) -> None:
    """Wrapper that creates its own DB session for background processing."""
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        await textbook_service.process_textbook(textbook_id, db)
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Processing progress
# ---------------------------------------------------------------------------

@router.get("/{textbook_id}/progress", response_model=ApiResponse)
async def get_progress(
    textbook_id: int,
    db: Session = Depends(get_db),
):
    """Get the current processing progress for a textbook."""
    textbook = db.get(Textbook, textbook_id)
    if not textbook:
        raise HTTPException(status_code=404, detail="Textbook not found")

    progress = textbook_service.get_progress(textbook_id, db)
    return ApiResponse(data=progress)


# ---------------------------------------------------------------------------
# Get specific page
# ---------------------------------------------------------------------------

@router.get("/{textbook_id}/pages/{page_number}", response_model=ApiResponse)
async def get_page(
    textbook_id: int,
    page_number: int,
    db: Session = Depends(get_db),
):
    """Get the content of a specific textbook page."""
    textbook = db.get(Textbook, textbook_id)
    if not textbook:
        raise HTTPException(status_code=404, detail="Textbook not found")

    page = (
        db.query(TextbookPage)
        .filter_by(textbook_id=textbook_id, page_number=page_number)
        .first()
    )
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    return ApiResponse(
        data=TextbookPageResponse.model_validate(page).model_dump()
    )


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

@router.delete("/{textbook_id}", response_model=ApiResponse)
async def delete_textbook(
    textbook_id: int,
    db: Session = Depends(get_db),
):
    """Delete a textbook and all its pages, along with the uploaded file."""
    textbook = db.get(Textbook, textbook_id)
    if not textbook:
        raise HTTPException(status_code=404, detail="Textbook not found")

    # Remove physical files
    try:
        pdf_path = Path(textbook.file_path)
        if pdf_path.exists():
            pdf_path.unlink()
        # Remove extracted page images directory
        img_dir = pdf_path.parent / f"{textbook.id}_pages"
        if img_dir.exists():
            import shutil
            shutil.rmtree(img_dir, ignore_errors=True)
    except Exception:
        pass  # Non-fatal – still delete the DB record

    db.delete(textbook)
    db.commit()

    return ApiResponse(success=True, message="Textbook deleted")
