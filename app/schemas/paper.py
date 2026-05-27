from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import PageParams
from app.schemas.question import QuestionResponse


# ---------------------------------------------------------------------------
# Nested helpers
# ---------------------------------------------------------------------------

class PaperQuestionCreate(BaseModel):
    """A single question slot inside a paper."""

    question_id: int
    section_name: str = Field(..., max_length=100)
    sort_order: int = Field(ge=0)
    score: float = Field(ge=0)


class QuestionSpec(BaseModel):
    """Specification for one question group during paper generation."""

    question_type: str
    difficulty: int = Field(..., ge=1, le=5)
    count: int = Field(..., ge=1)
    score_each: float = Field(..., gt=0)


# ---------------------------------------------------------------------------
# Create / Update
# ---------------------------------------------------------------------------

class PaperCreate(BaseModel):
    """Schema for manually creating a paper."""

    title: str = Field(..., max_length=200)
    subject_id: int
    grade_id: int
    paper_type: str = Field(..., max_length=30, description="e.g. midterm, final, quiz")
    total_score: float
    duration_min: Optional[int] = None
    format: str = Field(default="A4", max_length=10)
    instructions: Optional[str] = None
    questions: list[PaperQuestionCreate] = Field(default_factory=list)


class PaperUpdate(BaseModel):
    """Schema for updating a paper (all fields optional)."""

    title: Optional[str] = None
    paper_type: Optional[str] = None
    total_score: Optional[float] = None
    duration_min: Optional[int] = None
    format: Optional[str] = None
    instructions: Optional[str] = None
    status: Optional[str] = None


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------

class PaperQuestionResponse(BaseModel):
    id: int
    paper_id: int
    question_id: int
    section_name: str
    sort_order: int
    score: float
    question: Optional[QuestionResponse] = None

    model_config = {"from_attributes": True}


class PaperResponse(BaseModel):
    """Full paper representation including nested questions."""

    id: int
    title: str
    subject_id: int
    grade_id: int
    paper_type: str
    total_score: float
    duration_min: Optional[int] = None
    format: str = "A4"
    instructions: Optional[str] = None
    created_by: Optional[int] = None
    status: str = "draft"
    created_at: datetime
    paper_questions: list[PaperQuestionResponse] = []

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

class PaperFilter(BaseModel):
    """Query parameters for listing papers."""

    subject_id: Optional[int] = None
    grade_id: Optional[int] = None
    paper_type: Optional[str] = None
    status: Optional[str] = None
    keyword: Optional[str] = None
    page_params: PageParams = Field(default_factory=PageParams)


# ---------------------------------------------------------------------------
# AI generation
# ---------------------------------------------------------------------------

class PaperGenerateRequest(BaseModel):
    """Request body for AI paper generation."""

    subject_id: int
    grade_id: int
    paper_type: str = Field(..., max_length=30)
    question_specs: list[QuestionSpec] = Field(..., min_length=1)
    format: str = Field(default="A4", max_length=10)
    title: Optional[str] = None
    duration_min: Optional[int] = None
