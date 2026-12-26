"""Xử lý thông báo: ai gửi được cho ai, thứ tự hiện, tình trạng từng người nhận.

Giải thích: docs/giai_thich/thong_bao.md

| Vai trò                | Gửi được cho                                          |
|------------------------|-------------------------------------------------------|
| hai loại quản trị viên | mọi người, từng lớp (cả giảng viên của lớp), từng người |
| giảng viên             | học viên của lớp mình phụ trách, cả lớp hoặc từng người |
| học viên               | không gửi                                             |
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Literal

from fastapi import HTTPException, status
from sqlalchemy import Select, and_, case, func, select
from sqlalchemy.orm import Session, selectinload

from app.contracts import Role
from app.core.security import LOCKED
from app.modules.auth.models import ClassGroup, User
from app.modules.notices.models import Notice, NoticeRecipient

PAGE_SIZE = 50
Step = Literal["read", "received", "done"]
_STEPS: tuple[Step, ...] = ("read", "received", "done")  # làm bước sau là đã qua các bước trước


def utc_now() -> datetime:
    """Giờ UTC không kèm múi giờ, đúng dạng CSDL lưu."""
    return datetime.now(UTC).replace(tzinfo=None)


def _invalid(message: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, message)


def _not_found() -> HTTPException:
    # Không phân biệt "không có" với "không phải của bạn", để không lộ thông báo của người khác
    return HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy thông báo")


# ---------- Ai gửi được cho ai ----------


def allowed_classes(db: Session, sender: User) -> list[ClassGroup]:
    if sender.is_admin:
        return list(db.scalars(select(ClassGroup).order_by(ClassGroup.code)))
    return sorted(sender.classes, key=lambda group: group.code)


def allowed_people(db: Session, sender: User) -> list[User]:
    """Những người `sender` gửi được: không gồm chính mình và tài khoản đã khoá."""
    query = select(User).where(User.id != sender.id, User.password_hash != LOCKED)
    if not sender.is_admin:
        # Quản trị viên và giảng viên khác cũng có thể nằm trong lớp, nhưng không phải người được giao bài
        query = query.where(
            User.role == Role.STUDENT.value,
            User.classes.any(ClassGroup.id.in_([group.id for group in sender.classes])),
        )
    return list(db.scalars(query.options(selectinload(User.classes)).order_by(User.full_name, User.username)))


def choose_recipients(
    db: Session, sender: User, to_all: bool, class_ids: list[int], user_ids: list[int]
) -> tuple[list[User], str]:
    """Đổi lựa chọn thành danh sách người nhận (mỗi người một lần) và dòng mô tả nơi gửi.

    Danh sách chốt ngay lúc gửi: người vào lớp sau đó không nhận thông báo cũ.
    """
    people = allowed_people(db, sender)
    if to_all:
        if not sender.is_admin:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ quản trị viên được gửi cho tất cả mọi người")
        chosen, audience = people, "Tất cả mọi người"
    else:
        groups = {group.id: group for group in allowed_classes(db, sender)}
        if not set(class_ids) <= groups.keys():
            raise _invalid("Có lớp không tồn tại hoặc bạn không phụ trách")
        if not set(user_ids) <= {user.id for user in people}:
            raise _invalid("Có người nhận không tồn tại, đã bị khoá hoặc không phải học viên lớp bạn phụ trách")
        chosen = [
            user
            for user in people
            if user.id in user_ids or any(group.id in class_ids for group in user.classes)
        ]
        parts = [group.code for group in groups.values() if group.id in class_ids]
        if user_ids:
            parts.append(f"{len(set(user_ids))} người chọn riêng")
        audience = ", ".join(parts)
    if not chosen:
        raise _invalid("Chưa có người nhận nào")
    return chosen, audience


# ---------- Người nhận ----------


def inbox(user: User) -> Select[tuple[Notice, NoticeRecipient, str]]:
    """Thông báo của `user`, việc khẩn chưa xong nằm trên cùng.

    Thứ tự: (1) khẩn và chưa hoàn thành, hạn gần nhất trước; (2) còn lại, mới nhất trước.
    Khẩn mà đã hoàn thành thì xếp theo nhóm 2, để việc còn phải làm không bị đẩy xuống.
    """
    pending_urgent = and_(Notice.urgent, NoticeRecipient.done_at.is_(None))
    return (
        select(Notice, NoticeRecipient, User.full_name)
        .join(NoticeRecipient, NoticeRecipient.notice_id == Notice.id)
        .join(User, User.id == Notice.sender_id)
        .where(NoticeRecipient.user_id == user.id)
        .order_by(
            case((pending_urgent, 0), else_=1),
            case((pending_urgent, Notice.due_at)),  # nhóm 2 nhận NULL như nhau nên không ảnh hưởng thứ tự
            Notice.created_at.desc(),
            Notice.id.desc(),
        )
    )


def count_unread(db: Session, user: User) -> tuple[int, int]:
    """(số tin chưa đọc, số việc khẩn chưa hoàn thành) để hiện trên chuông."""
    unread = func.count(case((NoticeRecipient.read_at.is_(None), 1)))
    urgent = func.count(case((and_(Notice.urgent, NoticeRecipient.done_at.is_(None)), 1)))
    row = db.execute(
        select(unread, urgent)
        .join(Notice, Notice.id == NoticeRecipient.notice_id)
        .where(NoticeRecipient.user_id == user.id)
    ).one()
    return row[0], row[1]


def mark(db: Session, user: User, notice_id: int, step: Step) -> NoticeRecipient:
    """Ghi mốc cho bước `step` và các bước trước nó. Bấm lại thì giữ mốc của lần đầu."""
    recipient = db.get(NoticeRecipient, (notice_id, user.id))
    if recipient is None:
        raise _not_found()
    now = utc_now()
    for name in _STEPS[: _STEPS.index(step) + 1]:
        if getattr(recipient, f"{name}_at") is None:
            setattr(recipient, f"{name}_at", now)
    db.commit()
    return recipient


# ---------- Người gửi ----------


def sent(user: User) -> Select:
    """Thông báo `user` đã gửi kèm số người đã đọc, đã nhận, đã hoàn thành. count(cột) bỏ qua NULL."""
    return (
        select(
            Notice,
            func.count(NoticeRecipient.user_id),
            func.count(NoticeRecipient.read_at),
            func.count(NoticeRecipient.received_at),
            func.count(NoticeRecipient.done_at),
        )
        .outerjoin(NoticeRecipient, NoticeRecipient.notice_id == Notice.id)
        .where(Notice.sender_id == user.id)
        .group_by(Notice.id)
        .order_by(Notice.created_at.desc(), Notice.id.desc())
    )


def recipients(db: Session, sender: User, notice_id: int) -> list[tuple[User, NoticeRecipient]]:
    """Tình trạng từng người, ai chưa xong đứng trước. Chỉ người gửi xem được."""
    notice = db.get(Notice, notice_id)
    if notice is None or notice.sender_id != sender.id:
        raise _not_found()
    query = (
        select(User, NoticeRecipient)
        .join(NoticeRecipient, NoticeRecipient.user_id == User.id)
        .where(NoticeRecipient.notice_id == notice_id)
        .order_by(
            NoticeRecipient.done_at.is_not(None),
            NoticeRecipient.received_at.is_not(None),
            NoticeRecipient.read_at.is_not(None),
            User.full_name,
            User.username,
        )
    )
    return [(row[0], row[1]) for row in db.execute(query)]


def get_with_file(db: Session, user: User, notice_id: int) -> Notice:
    """Thông báo có tệp đính kèm mà `user` là người gửi hoặc người nhận."""
    notice = db.get(Notice, notice_id)
    if notice is None or notice.file_path is None:
        raise _not_found()
    if notice.sender_id != user.id and db.get(NoticeRecipient, (notice_id, user.id)) is None:
        raise _not_found()
    return notice
