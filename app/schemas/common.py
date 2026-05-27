from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel):
    """Standard API response wrapper."""

    success: bool = True
    message: str = "ok"
    data: Any = None


class PageParams(BaseModel):
    """Pagination input parameters."""

    page: int = Field(default=1, ge=1, description="Page number (1-based)")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")


class PageResult(BaseModel):
    """Paginated result wrapper."""

    items: list[Any]
    total: int
    page: int
    page_size: int
