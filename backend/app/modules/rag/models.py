"""Nhật ký hỏi đáp, đánh dấu của giảng viên và lịch sử hội thoại. Người trình bày: Nguyễn Đức Anh."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


def utc_now() -> datetime:
    """Giờ UTC không kèm múi giờ, giống CURRENT_TIMESTAMP nhưng có phần lẻ của giây để xếp thứ tự."""
    return datetime.now(UTC).replace(tzinfo=None)


class QaLog(Base):
    __tablename__ = "qa_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    course_id: Mapped[int | None] = mapped_column(
        ForeignKey("courses.id", ondelete="SET NULL"), nullable=True  # xoá học phần vẫn giữ nhật ký
    )
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    found: Mapped[bool] = mapped_column(Boolean)
    citations: Mapped[list] = mapped_column(JSON)  # list[Citation] dạng dict
    latency_ms: Mapped[int] = mapped_column(Integer)
    # Giảng viên đánh dấu
    flagged_wrong: Mapped[bool] = mapped_column(Boolean, default=False)
    flag_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    corrected_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Conversation(Base):
    """Một cuộc trò chuyện của một người dùng. Chỉ chính người đó xem được."""

    __tablename__ = "conversations"
    # Không cấp lại id vừa xoá: câu trả lời đang viết dở sẽ không rơi vào cuộc trò chuyện khác
    __table_args__ = {"sqlite_autoincrement": True}

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)


class ConversationTurn(Base):
    """Một lượt hỏi đáp trong cuộc trò chuyện; nội dung nằm ở qa_logs."""

    __tablename__ = "conversation_turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), index=True)
    log_id: Mapped[int] = mapped_column(ForeignKey("qa_logs.id", ondelete="CASCADE"))
