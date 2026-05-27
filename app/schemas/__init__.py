from app.schemas.common import ApiResponse, PageParams, PageResult
from app.schemas.question import (
    QuestionCreate,
    QuestionFilter,
    QuestionGenerateRequest,
    QuestionResponse,
    QuestionUpdate,
)
from app.schemas.paper import (
    PaperCreate,
    PaperFilter,
    PaperGenerateRequest,
    PaperQuestionCreate,
    PaperQuestionResponse,
    PaperResponse,
    PaperUpdate,
    QuestionSpec,
)
from app.schemas.textbook import (
    TextbookCreate,
    TextbookDetailResponse,
    TextbookPageBrief,
    TextbookPageResponse,
    TextbookResponse,
)

__all__ = [
    "ApiResponse",
    "PageParams",
    "PageResult",
    "QuestionCreate",
    "QuestionFilter",
    "QuestionGenerateRequest",
    "QuestionResponse",
    "QuestionUpdate",
    "PaperCreate",
    "PaperFilter",
    "PaperGenerateRequest",
    "PaperQuestionCreate",
    "PaperQuestionResponse",
    "PaperResponse",
    "PaperUpdate",
    "QuestionSpec",
    "TextbookCreate",
    "TextbookDetailResponse",
    "TextbookPageBrief",
    "TextbookPageResponse",
    "TextbookResponse",
]
