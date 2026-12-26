"""Hỏi trợ lý, ghi nhật ký hỏi đáp và cho giảng viên xem lại.

Người trình bày: Nguyễn Đức Anh.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.contracts import Answer, Role
from app.modules.auth.models import User
from app.modules.library.models import Course, Document, DocumentVersion
from app.modules.library.permissions import allowed_version_ids, can_view_clause
from app.modules.rag import conversations, pipeline
from app.modules.rag.models import QaLog

PAGE_SIZE = 20


Emit = Callable[[dict], None]


def check_course(db: Session, course_id: int | None) -> None:
    if course_id is not None and db.get(Course, course_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy học phần")


def ask(db: Session, user: User, question: str, course_id: int | None) -> Answer:
    """Trả lời từ những tài liệu người hỏi được xem, rồi ghi nhật ký."""
    check_course(db, course_id)
    answer, _ = _answer(db, user, question, course_id)
    db.commit()
    return answer


def ask_in_conversation(
    db: Session, user: User, question: str, course_id: int | None, conversation_id: int | None, emit: Emit
) -> dict:
    """Như ask, nhưng báo tiến độ qua emit và lưu lượt hỏi vào hội thoại. Trả về sự kiện kết thúc."""
    answer, log = _answer(db, user, question, course_id, emit)
    conversation = conversations.append(db, log, conversation_id)
    db.commit()
    return {"type": "done", "answer": asdict(answer), "conversation_id": conversation and conversation.id}


def _answer(
    db: Session, user: User, question: str, course_id: int | None, emit: Emit | None = None
) -> tuple[Answer, QaLog]:
    """Câu trả lời và nhật ký của nó. Nhật ký chưa commit."""
    started = time.perf_counter()
    user_id = user.id

    chunks = pipeline.retrieve(question, allowed_version_ids(db, user, course_id))
    titles = dict(
        db.execute(
            select(DocumentVersion.id, Document.title)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(DocumentVersion.id.in_({c.version_id for c in chunks}))
        ).all()
    )
    chunks = [c for c in chunks if c.version_id in titles]  # tài liệu vừa bị xoá thì bỏ
    db.commit()  # trả kết nối CSDL lại cho người khác trong lúc chờ LLM (có thể cả phút)

    on_text = None
    if emit is not None:
        pages = dict.fromkeys((titles[c.version_id], c.page_no) for c in chunks)
        emit({"type": "reading", "pages": [{"document_title": title, "page_no": no} for title, no in pages]})

        def on_text(text: str) -> None:
            emit({"type": "text", "text": text})

    answer = pipeline.answer(question, chunks, titles, on_text)
    log = QaLog(
        user_id=user_id,
        course_id=course_id,
        question=question,
        answer=answer.text,
        found=answer.found,
        citations=[asdict(c) for c in answer.citations],
        latency_ms=round((time.perf_counter() - started) * 1000),
    )
    db.add(log)
    return answer, log


def visible_turns(db: Session, user: User, conversation_id: int) -> list[tuple[QaLog, bool]]:
    """Các lượt trong hội thoại, kèm việc người dùng CÒN được xem mọi nguồn đã dẫn hay không.

    Quyền có thể bị rút sau khi hỏi. Câu trả lời chứa nội dung tài liệu nên phải kiểm tra lại mỗi lần mở.
    """
    logs = conversations.turns(db, conversations.get(db, user, conversation_id))
    visible = _visible_versions(db, user)
    return [(log, _can_review(user, log.citations, visible)) for log in logs]


# ---------- Giảng viên xem lại ----------


def _visible_versions(db: Session, user: User) -> set[int]:
    """Mọi phiên bản (cả bản cũ) của các tài liệu người dùng được xem."""
    query = (
        select(DocumentVersion.id)
        .join(Document, Document.id == DocumentVersion.document_id)
        .where(can_view_clause(user))
    )
    return set(db.scalars(query))


def _can_review(user: User, citations: list[dict], visible: set[int]) -> bool:
    """Câu trả lời và trích dẫn chứa nội dung tài liệu, nên phải xem được MỌI nguồn mới được đọc.

    Tài liệu đã xoá không còn trong `visible`, nên chỉ admin xem được nhật ký trích từ tài liệu đó.
    """
    return user.role == Role.ADMIN.value or all(c["version_id"] in visible for c in citations)


def list_logs(
    db: Session, user: User, course_id: int | None, flagged: bool | None, page: int
) -> tuple[list[tuple[QaLog, str]], int]:
    """Một trang nhật ký (kèm họ tên người hỏi), mới nhất trước, và tổng số bản ghi được xem."""
    query = select(QaLog.id, QaLog.citations).order_by(QaLog.id.desc())
    if course_id is not None:
        query = query.where(QaLog.course_id == course_id)
    if flagged is not None:
        query = query.where(QaLog.flagged_wrong == flagged)
    visible = _visible_versions(db, user)
    ids = [log_id for log_id, citations in db.execute(query) if _can_review(user, citations, visible)]
    wanted = ids[(page - 1) * PAGE_SIZE : page * PAGE_SIZE]
    rows = db.execute(
        select(QaLog, User.full_name)
        .join(User, User.id == QaLog.user_id)
        .where(QaLog.id.in_(wanted))
        .order_by(QaLog.id.desc())
    )
    return [(log, name) for log, name in rows], len(ids)


def reviewable_questions(db: Session, user: User, since: datetime, course_id: int | None) -> list[str]:
    """Câu hỏi từ thời điểm `since`, mới nhất trước, cùng quy tắc quyền như list_logs (cho thống kê)."""
    query = (
        select(QaLog.question, QaLog.citations)
        .where(QaLog.created_at >= since)
        .order_by(QaLog.id.desc())
    )
    if course_id is not None:
        query = query.where(QaLog.course_id == course_id)
    visible = _visible_versions(db, user)
    return [question for question, citations in db.execute(query) if _can_review(user, citations, visible)]


def flag(db: Session, user: User, log_id: int, changes: dict) -> tuple[QaLog, str]:
    """Đánh dấu đúng/sai, ghi chú, sửa câu trả lời. Trường không gửi lên thì giữ nguyên."""
    log = db.get(QaLog, log_id)
    if log is None or not _can_review(user, log.citations, _visible_versions(db, user)):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy câu hỏi")
    for name, value in changes.items():
        setattr(log, name, value)
    log.reviewed_by = user.id
    db.commit()
    return log, db.get(User, log.user_id).full_name
