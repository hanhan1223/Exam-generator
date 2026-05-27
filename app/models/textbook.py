from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Textbook(Base):
    __tablename__ = "textbooks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    subject_id: Mapped[int] = mapped_column(Integer, ForeignKey("subjects.id"), nullable=False)
    grade_id: Mapped[int] = mapped_column(Integer, ForeignKey("grades.id"), nullable=False)
    publisher: Mapped[Optional[str]] = mapped_column(String(100))
    edition: Mapped[Optional[str]] = mapped_column(String(50))
    file_path: Mapped[str] = mapped_column(Text, nullable=False)
    total_pages: Mapped[Optional[int]] = mapped_column(Integer)
    processing_status: Mapped[str] = mapped_column(String(20), default="pending")
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())

    pages: Mapped[list["TextbookPage"]] = relationship(
        back_populates="textbook", cascade="all, delete-orphan", order_by="TextbookPage.page_number"
    )


class TextbookPage(Base):
    __tablename__ = "textbook_pages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    textbook_id: Mapped[int] = mapped_column(Integer, ForeignKey("textbooks.id", ondelete="CASCADE"), nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    image_path: Mapped[Optional[str]] = mapped_column(Text)
    raw_text: Mapped[Optional[str]] = mapped_column(Text)
    structured_data: Mapped[Optional[str]] = mapped_column(Text)
    is_processed: Mapped[bool] = mapped_column(Boolean, default=False)

    textbook: Mapped["Textbook"] = relationship(back_populates="pages")
