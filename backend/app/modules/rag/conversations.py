"""Lịch sử hội thoại của từng người dùng. Người trình bày: Nguyễn Đức Anh.

Nội dung hỏi đáp chỉ lưu một nơi là qa_logs; hội thoại chỉ giữ thứ tự các lượt. Nhờ đó xoá hội thoại không làm
mất nhật ký mà giảng viên cần xem lại.
"""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.auth.models import User
from app.modules.rag.models import Conversation, ConversationTurn, QaLog, utc_now

MAX_LISTED = 50
_TITLE_LENGTH = 80


def find(db: Session, user_id: int, conversation_id: int) -> Conversation | None:
    """Hội thoại của chính người này, hoặc None."""
    return db.scalar(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id)
    )


def get(db: Session, user: User, conversation_id: int) -> Conversation:
    """Hội thoại của người khác cũng báo 404, để không lộ là nó có tồn tại (kể cả với quản trị viên)."""
    conversation = find(db, user.id, conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy cuộc trò chuyện")
    return conversation


def list_mine(db: Session, user: User) -> list[Conversation]:
    query = select(Conversation).where(Conversation.user_id == user.id)
    return list(db.scalars(query.order_by(Conversation.updated_at.desc(), Conversation.id.desc()).limit(MAX_LISTED)))


def turns(db: Session, conversation: Conversation) -> list[QaLog]:
    """Các lượt hỏi đáp, cũ trước."""
    return list(
        db.scalars(
            select(QaLog)
            .join(ConversationTurn, ConversationTurn.log_id == QaLog.id)
            .where(ConversationTurn.conversation_id == conversation.id)
            .order_by(ConversationTurn.id)
        )
    )


def append(db: Session, log: QaLog, conversation_id: int | None) -> Conversation | None:
    """Nối một lượt vào hội thoại; chưa có hội thoại thì mở mới, lấy câu hỏi đầu làm tên. Chưa commit.

    Trả về None khi người dùng đã xoá hội thoại trong lúc chờ trả lời: không tự tạo lại thứ họ vừa xoá.
    """
    if conversation_id is None:
        title = " ".join(log.question.split())
        if len(title) > _TITLE_LENGTH:
            title = title[: _TITLE_LENGTH - 1].rstrip() + "…"
        conversation = Conversation(user_id=log.user_id, title=title)
        db.add(conversation)
    else:
        conversation = find(db, log.user_id, conversation_id)
        if conversation is None:
            return None
    conversation.updated_at = utc_now()
    db.flush()  # để có id của nhật ký và hội thoại
    db.add(ConversationTurn(conversation_id=conversation.id, log_id=log.id))
    return conversation


def delete(db: Session, user: User, conversation_id: int) -> None:
    db.delete(get(db, user, conversation_id))
    db.commit()
