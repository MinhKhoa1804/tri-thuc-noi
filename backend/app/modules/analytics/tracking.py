"""Theo dõi học tập: học viên nào đã làm trắc nghiệm, giảng viên nào đã giao việc gì.

Giảng viên chỉ thấy bộ ôn tập mình tạo và việc mình giao; quản trị viên thấy tất cả.
Tình trạng từng người của một thông báo vẫn chỉ người gửi xem được, ở trang Thông báo.
"""

from __future__ import annotations

from collections import defaultdict

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.contracts import Role
from app.modules.auth.models import User
from app.modules.library.permissions import students_who_can_view
from app.modules.notices.models import Notice, NoticeRecipient
from app.modules.study import service as study
from app.modules.study.cards import OPTIONS
from app.modules.study.models import StudyAttempt

PAGE_SIZE = 50


def _ratio(attempt: StudyAttempt) -> float:
    return attempt.correct / attempt.total


def _attempts(db: Session, set_ids: list[int]) -> dict[int, dict[int, list[StudyAttempt]]]:
    """Mã bộ -> mã học viên -> các lần làm, cũ trước."""
    result: dict[int, dict[int, list[StudyAttempt]]] = defaultdict(lambda: defaultdict(list))
    query = select(StudyAttempt).where(StudyAttempt.set_id.in_(set_ids)).order_by(StudyAttempt.id)
    for attempt in db.scalars(query):
        result[attempt.set_id][attempt.user_id].append(attempt)
    return result


def _own_students(user: User) -> set[int] | None:
    """Học viên các lớp mà giảng viên phụ trách. None là không giới hạn (quản trị viên)."""
    if user.is_admin:
        return None
    return {member.id for group in user.classes for member in group.members if member.role == Role.STUDENT.value}


def _expected(viewers: set[int], done: set[int], published: bool, own: set[int] | None) -> set[int]:
    """Những học viên cần theo dõi ở một bộ: ai đã làm, cộng ai làm được mà chưa làm.

    Tài liệu mở cho mọi học viên thì giảng viên chỉ thấy tên người chưa làm trong lớp mình, không thấy cả trường.
    """
    waiting = viewers if published else set()
    return done | (waiting if own is None else waiting & own)


def study_sets(db: Session, user: User) -> list[dict]:
    """Mỗi bộ ôn tập một dòng, mới nhất trước. O(số bộ × số học viên + số lần làm)."""
    managed = [row for row in study.list_sets(db, user) if study.can_manage(user, row[0])]
    attempts = _attempts(db, [study_set.id for study_set, _, _ in managed])
    viewers = students_who_can_view(db, {document.id for _, document, _ in managed})
    creators = dict(db.execute(select(User.id, User.full_name)).all())
    own = _own_students(user)
    rows = []
    for study_set, document, card_count in managed:
        done = attempts.get(study_set.id, {})
        if not done and (not study_set.published or card_count < OPTIONS):
            continue  # bộ nháp, hoặc quá ít thẻ nên không có trắc nghiệm: chưa có gì để theo dõi
        best = [max(map(_ratio, tries)) for tries in done.values()]
        rows.append(
            {
                "id": study_set.id,
                "title": study_set.title,
                "document_title": document.title,
                "creator": creators[study_set.created_by],
                "created_at": study_set.created_at,
                "published": study_set.published,
                "students": len(_expected(viewers[document.id], set(done), study_set.published, own)),
                "done": len(done),
                "average": sum(best) / len(best) if best else None,  # trung bình lần làm tốt nhất, từ 0 đến 1
            }
        )
    return rows


def set_students(db: Session, user: User, set_id: int) -> list[dict]:
    """Từng học viên của một bộ, ai chưa làm đứng trước."""
    study_set, document, _ = study.get_set(db, user, set_id)
    if not study.can_manage(user, study_set):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ người tạo hoặc quản trị viên xem được kết quả")
    attempts = _attempts(db, [set_id]).get(set_id, {})
    viewers = students_who_can_view(db, {document.id})[document.id]
    ids = _expected(viewers, set(attempts), study_set.published, _own_students(user))
    people = db.scalars(
        select(User).where(User.id.in_(ids)).options(selectinload(User.classes)).order_by(User.full_name, User.username)
    )
    rows = []
    for person in people:
        tries = attempts.get(person.id, [])
        best = max(tries, key=_ratio, default=None)
        rows.append(
            {
                "username": person.username,
                "full_name": person.full_name,
                "classes": sorted(group.code for group in person.classes),
                "attempts": len(tries),
                "best_correct": best and best.correct,
                "best_total": best and best.total,
                "last_at": tries[-1].created_at if tries else None,
            }
        )
    return sorted(rows, key=lambda row: row["attempts"] > 0)  # sắp xếp ổn định nên trong mỗi nhóm vẫn theo tên


def assignments(db: Session, user: User, page: int) -> tuple[list[dict], int]:
    """Việc đã giao qua trang Thông báo, mới nhất trước, kèm người giao và số người đã xong."""
    mine = [] if user.is_admin else [Notice.sender_id == user.id]
    total = db.scalar(select(func.count(Notice.id)).where(*mine))
    rows = db.execute(
        select(
            Notice,
            User.full_name,
            func.count(NoticeRecipient.user_id),
            func.count(NoticeRecipient.read_at),
            func.count(NoticeRecipient.done_at),
        )
        .join(User, User.id == Notice.sender_id)
        .outerjoin(NoticeRecipient, NoticeRecipient.notice_id == Notice.id)
        .where(*mine)
        .group_by(Notice.id, User.full_name)
        .order_by(Notice.created_at.desc(), Notice.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    )
    own = ("id", "title", "audience", "due_at", "urgent", "created_at")
    items = [
        {name: getattr(notice, name) for name in own}
        | {"sender": sender, "recipients": recipients, "read": read, "done": done}
        for notice, sender, recipients, read, done in rows
    ]
    return items, total
