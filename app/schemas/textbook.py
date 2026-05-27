"""Textbook schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------

class TextbookCreate(BaseModel):
    """Schema for creating a textbook (metadata only, file uploaded separately)."""

    title: str = Field(..., max_length=200)
    subject_id: int
    grade_id: int
    publisher: Optional[str] = Field(None, max_length=100)
    edition: Optional[str] = Field(None, max_length=50)


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------

class TextbookPageResponse(BaseModel):
    """Single page detail."""

    id: int
    textbook_id: int
    page_number: int
    image_path: Optional[str] = None
    raw_text: Optional[str] = None
    structured_data: Optional[str] = None
    is_processed: bool = False

    model_config = {"from_attributes": True}


class TextbookPageBrief(BaseModel):
    """Compact page info included in textbook list responses."""

    page_number: int
    is_processed: bool = False

    model_config = {"from_attributes": True}


class TextbookResponse(BaseModel):
    """Full textbook representation returned by the API."""

    id: int
    title: str
    subject_id: int
    grade_id: int
    publisher: Optional[str] = None
    edition: Optional[str] = None
    file_path: str
    total_pages: Optional[int] = None
    processing_status: str = "pending"
    created_at: datetime
    pages: list[TextbookPageBrief] = []

    model_config = {"from_attributes": True}


class TextbookDetailResponse(TextbookResponse):
    """Textbook with full page details."""

    pages: list[TextbookPageResponse] = []  # type: ignore[assignment]
