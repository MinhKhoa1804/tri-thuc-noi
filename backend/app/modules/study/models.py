"""Bộ ôn tập và các thẻ ghi nhớ. Người trình bày: Nguyễn Đức Anh."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


class StudySet(Base):
    __tablename__ = "study_sets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Gắn với phiên bản chứ không chỉ tài liệu, để số trang luôn đúng khi tài liệu có bản mới
    version_id: Mapped[int] = mapped_column(ForeignKey("document_versions.id", ondelete="CASCADE"))
    title: Mapped[str] = mapped_column(String(255))
    page_from: Mapped[int] = mapped_column(Integer)
    page_to: Mapped[int] = mapped_column(Integer)
    target: Mapped[int] = mapped_column(Integer)  # số thẻ mong muốn
    status: Mapped[str] = mapped_column(String(16), default="pending")  # pending -> ready | failed
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    published: Mapped[bool] = mapped_column(Boolean, default=False)  # học viên chỉ thấy bộ đã công bố
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    cards: Mapped[list[StudyCard]] = relationship(order_by="StudyCard.page_no, StudyCard.id", viewonly=True)


class StudyCard(Base):
    __tablename__ = "study_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    set_id: Mapped[int] = mapped_column(ForeignKey("study_sets.id", ondelete="CASCADE"))
    page_no: Mapped[int] = mapped_column(Integer)
    term: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)
