from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import PageParams


# ---------------------------------------------------------------------------
# Create / Update
# ---------------------------------------------------------------------------

class QuestionCreate(BaseModel):
    """Schema for manually creating a question."""

    subject_id: int
    grade_id: int
    question_type: str = Field(..., max_length=30, description="e.g. choice, fill, solve")
    difficulty: int = Field(..., ge=1, le=5)
    content: str
    options: Optional[str] = None  # JSON string
    answer: str
    explanation: Optional[str] = None
    score_default: float = 0
    knowledge_point_ids: list[int] = Field(default_factory=list)


class QuestionUpdate(BaseModel):
    """Schema for updating a question (all fields optional)."""

    subject_id: Optional[int] = None
    grade_id: Optional[int] = None
    question_type: Optional[str] = None
    difficulty: Optional[int] = Field(default=None, ge=1, le=5)
    content: Optional[str] = None
    options: Optional[str] = None
    answer: Optional[str] = None
    explanation: Optional[str] = None
    score_default: Optional[float] = None
    knowledge_point_ids: Optional[list[int]] = None


# ---------------------------------------------------------------------------
# Response
# ---------------------------------------------------------------------------

class KnowledgePointBrief(BaseModel):
    id: int
    name: str
    code: str

    model_config = {"from_attributes": True}


class QuestionResponse(BaseModel):
    """Full question representation returned by the API."""

    id: int
    subject_id: int
    grade_id: int
    question_type: str
    difficulty: int
    content: str
    options: Optional[str] = None
    answer: str
    explanation: Optional[str] = None
    source: Optional[str] = None
    source_ref: Optional[str] = None
    score_default: float = 0
    usage_count: int = 0
    avg_accuracy: Optional[float] = None
    is_approved: bool = False
    created_at: datetime
    updated_at: datetime
    knowledge_points: list[KnowledgePointBrief] = []

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

class QuestionFilter(BaseModel):
    """Query parameters for listing questions."""

    subject_id: Optional[int] = None
    grade_id: Optional[int] = None
    question_type: Optional[str] = None
    difficulty: Optional[int] = None
    source: Optional[str] = None
    keyword: Optional[str] = None
    page_params: PageParams = Field(default_factory=PageParams)


# ---------------------------------------------------------------------------
# AI generation
# ---------------------------------------------------------------------------

class QuestionGenerateRequest(BaseModel):
    """Request body for AI question generation."""

    subject_id: int
    grade_id: int
    question_type: str
    difficulty: int = Field(..., ge=1, le=5)
    count: int = Field(default=5, ge=1, le=50)
    knowledge_points: list[str] = Field(
        default_factory=list,
        description="Optional knowledge-point names to guide generation",
    )
