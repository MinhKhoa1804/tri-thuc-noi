"""Ghi nhật ký truy cập và tính số liệu cho trang Thống kê. Người trình bày: Khoa.

Các con số tổng (lượt truy cập, số tài liệu, số câu hỏi) tính trên toàn thư viện. Những gì để lộ
nội dung (tên tài liệu, câu hỏi) thì giảng viên chỉ thấy phần mình được xem; admin thấy tất cả.
"""

from __future__ import annotations

from collections import Counter
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.analytics.models import AccessLog
from app.modules.analytics.topics import Topic, group_questions
from app.modules.auth.models import User
from app.modules.library.models import Document
from app.modules.library.permissions import can_view_clause
from app.modules.rag.models import QaLog
from app.modules.rag.service import reviewable_questions

VN_OFFSET = timedelta(hours=7)  # Việt Nam không đổi giờ theo mùa nên cộng cố định là đủ


def log_access(
    db: Session, user: User, action: str, document_id: int | None = None, query: str | None = None
) -> None:
    """action: view | download | search | ask."""
    db.add(
        AccessLog(
            user_id=user.id, action=action, document_id=document_id, query=query[:512] if query else None
        )
    )
    db.commit()


# ---------- Thống kê ----------


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)  # CSDL lưu giờ UTC không kèm múi giờ


def _first_day(days: int) -> date:
    """Ngày đầu của khoảng `days` ngày gần nhất theo lịch Việt Nam, tính cả hôm nay."""
    return (_utc_now() + VN_OFFSET).date() - timedelta(days=days - 1)


def _since(days: int) -> datetime:
    """0 giờ (giờ Việt Nam) của ngày đầu, đổi về UTC để so với CSDL."""
    return datetime.combine(_first_day(days), time.min) - VN_OFFSET


def overview(db: Session, days: int) -> dict:
    """Lượt truy cập từng ngày (ngày trống là 0), số tài liệu, số câu hỏi, tỉ lệ chưa trả lời được."""
    # Gom theo ngày bằng Python: hàm đổi múi giờ của SQLite và PostgreSQL khác nhau. O(số lượt truy cập)
    times = db.scalars(select(AccessLog.created_at).where(AccessLog.created_at >= _since(days)))
    per_day = Counter((moment + VN_OFFSET).date() for moment in times)
    first = _first_day(days)
    calendar = [first + timedelta(days=i) for i in range(days)]

    found = dict(
        db.execute(
            select(QaLog.found, func.count()).where(QaLog.created_at >= _since(days)).group_by(QaLog.found)
        ).all()
    )
    questions = sum(found.values())
    return {
        "visits_by_day": [{"date": day, "count": per_day[day]} for day in calendar],
        "documents": db.scalar(select(func.count(Document.id))),
        "questions": questions,
        # Chưa có câu hỏi nào thì không có tỉ lệ, khác với "trả lời được hết" (0)
        "unanswered_rate": found.get(False, 0) / questions if questions else None,
    }


def top_documents(db: Session, user: User, days: int, limit: int) -> list[dict]:
    """Tài liệu được xem và tải nhiều nhất. Tài liệu đã xoá không còn tên nên không tính."""
    views = func.count().filter(AccessLog.action == "view")
    downloads = func.count().filter(AccessLog.action == "download")
    rows = db.execute(
        select(Document.id, Document.title, views, downloads)
        .join(AccessLog, AccessLog.document_id == Document.id)
        .where(AccessLog.created_at >= _since(days), AccessLog.action.in_(("view", "download")))
        .where(can_view_clause(user))
        .group_by(Document.id, Document.title)
        .order_by((views + downloads).desc(), Document.id)
        .limit(limit)
    )
    return [
        {"document_id": id_, "title": title, "views": seen, "downloads": taken}
        for id_, title, seen, taken in rows
    ]


def top_topics(db: Session, user: User, days: int, limit: int, course_id: int | None) -> list[Topic]:
    """Chủ đề được hỏi nhiều, gom từ những câu hỏi mà người xem được phép đọc."""
    return group_questions(reviewable_questions(db, user, _since(days), course_id), limit)
