"""Thông báo và tình trạng của từng người nhận. Giải thích: docs/giai_thich/thong_bao.md"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base


class Notice(Base):
    """Nội dung một thông báo. Gửi rồi thì không sửa, để mọi người cùng đọc một bản."""

    __tablename__ = "notices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    due_at: Mapped[datetime] = mapped_column(DateTime)  # giờ UTC
    urgent: Mapped[bool] = mapped_column(Boolean)
    audience: Mapped[str] = mapped_column(Text)  # nơi gửi tới lúc gửi, viết cho người đọc: "KTLT-01 và 2 người"
    # Tệp đính kèm, không bắt buộc. file_name là tên gốc, file_path là tên trên đĩa do storage sinh
    file_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    file_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class NoticeRecipient(Base):
    """Một người nhận của một thông báo. Ba mốc thời gian trống nghĩa là chưa làm bước đó."""

    __tablename__ = "notice_recipients"

    notice_id: Mapped[int] = mapped_column(ForeignKey("notices.id", ondelete="CASCADE"), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, index=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    received_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    done_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
