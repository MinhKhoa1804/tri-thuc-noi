"""Bộ ôn tập: bản tóm tắt và các thẻ ghi nhớ. Người trình bày: Nguyễn Đức Anh."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base


def _utc_now() -> datetime:
    """Giờ UTC có phần lẻ của giây; giờ do SQLite tự điền chỉ chính xác đến giây."""
    return datetime.now(UTC).replace(tzinfo=None)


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
    # Cùng với id giúp luồng nền nhận ra đúng bộ, vì SQLite cấp lại id của bộ vừa xoá (xem service.generate)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, server_default=func.now())

    cards: Mapped[list[StudyCard]] = relationship(order_by="StudyCard.page_no, StudyCard.id", viewonly=True)
    points: Mapped[list[StudyPoint]] = relationship(order_by="StudyPoint.id", viewonly=True)


class StudyPoint(Base):
    """Một ý chính của bản tóm tắt; thứ tự ghi (id) cũng là thứ tự trong chương."""

    __tablename__ = "study_points"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    set_id: Mapped[int] = mapped_column(ForeignKey("study_sets.id", ondelete="CASCADE"))
    page_no: Mapped[int] = mapped_column(Integer)
    heading: Mapped[str] = mapped_column(Text)  # tên mục trong chương, rỗng nếu chương không chia mục
    text: Mapped[str] = mapped_column(Text)


class StudyCard(Base):
    __tablename__ = "study_cards"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    set_id: Mapped[int] = mapped_column(ForeignKey("study_sets.id", ondelete="CASCADE"))
    page_no: Mapped[int] = mapped_column(Integer)
    term: Mapped[str] = mapped_column(Text)
    description: Mapped[str] = mapped_column(Text)


class StudyAttempt(Base):
    """Một lần học viên làm hết phần trắc nghiệm của một bộ. Mỗi lần làm lại là một dòng mới."""

    __tablename__ = "study_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    set_id: Mapped[int] = mapped_column(ForeignKey("study_sets.id", ondelete="CASCADE"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    correct: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)  # lưu kèm vì giảng viên có thể xoá bớt thẻ sau đó
    created_at: Mapped[datetime] = mapped_column(DateTime, default=_utc_now, server_default=func.now())
