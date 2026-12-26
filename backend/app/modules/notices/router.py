"""API thông báo (G-06). Giải thích: docs/giai_thich/thong_bao.md"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import AwareDatetime, BaseModel, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.db import get_db
from app.modules.auth.deps import CurrentUser, require_role
from app.modules.library import storage
from app.modules.library.schemas import UtcTime
from app.modules.library.service import store_upload
from app.modules.notices import service
from app.modules.notices.models import Notice, NoticeRecipient

router = APIRouter(prefix="/notices", tags=["notices"])

Db = Annotated[Session, Depends(get_db)]
staff_only = [Depends(require_role(Role.LECTURER))]
Page = Annotated[int, Query(ge=1)]

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Body = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]


class _NoticeBase(BaseModel):
    id: int
    title: str
    body: str
    due_at: UtcTime
    urgent: bool
    file_name: str | None
    created_at: UtcTime


class NoticeOut(_NoticeBase):
    sender: str
    read_at: UtcTime | None
    received_at: UtcTime | None
    done_at: UtcTime | None


class NoticePage(BaseModel):
    items: list[NoticeOut]
    total: int


class SentOut(_NoticeBase):
    audience: str
    recipients: int
    read: int
    received: int
    done: int


class SentPage(BaseModel):
    items: list[SentOut]
    total: int


class RecipientOut(BaseModel):
    username: str
    full_name: str
    read_at: UtcTime | None
    received_at: UtcTime | None
    done_at: UtcTime | None


class UnreadOut(BaseModel):
    unread: int
    urgent: int


class TargetClass(BaseModel):
    id: int
    code: str
    name: str


class TargetPerson(BaseModel):
    id: int
    username: str
    full_name: str
    class_ids: list[int]


class TargetsOut(BaseModel):
    can_send_all: bool
    classes: list[TargetClass]
    people: list[TargetPerson]


class StepIn(BaseModel):
    step: service.Step


def _base(notice: Notice) -> dict:
    return {name: getattr(notice, name) for name in _NoticeBase.model_fields}


def _steps(recipient: NoticeRecipient) -> dict:
    return {name: getattr(recipient, name) for name in ("read_at", "received_at", "done_at")}


# ---------- Người nhận ----------


@router.get("")
def list_inbox(db: Db, user: CurrentUser, page: Page = 1) -> NoticePage:
    """Thông báo gửi cho mình; việc khẩn chưa xong luôn nằm trên cùng, kể cả khi có nhiều trang."""
    total = db.scalar(select(func.count()).where(NoticeRecipient.user_id == user.id))
    rows = db.execute(service.inbox(user).limit(service.PAGE_SIZE).offset((page - 1) * service.PAGE_SIZE))
    items = [NoticeOut(**_base(notice), **_steps(recipient), sender=sender) for notice, recipient, sender in rows]
    return NoticePage(items=items, total=total)


@router.get("/unread")
def unread(db: Db, user: CurrentUser) -> UnreadOut:
    """Số liệu cho chuông; giao diện hỏi lại định kỳ nên chỉ đếm, không trả nội dung."""
    count, urgent = service.count_unread(db, user)
    return UnreadOut(unread=count, urgent=urgent)


@router.post("/{notice_id}/step", status_code=204)
def mark_step(notice_id: int, body: StepIn, db: Db, user: CurrentUser) -> None:
    """Người nhận báo đã đọc, đã nhận hoặc đã hoàn thành."""
    service.mark(db, user, notice_id, body.step)


@router.get("/{notice_id}/file", response_class=FileResponse)
def download_file(notice_id: int, db: Db, user: CurrentUser):
    notice = service.get_with_file(db, user, notice_id)
    path = storage.full_path(notice.file_path)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tệp không còn trên máy chủ")
    return FileResponse(path, filename=notice.file_name)


# ---------- Người gửi ----------


@router.get("/targets", dependencies=staff_only)
def targets(db: Db, user: CurrentUser) -> TargetsOut:
    """Các lớp và người mà mình gửi được, để chọn khi soạn."""
    return TargetsOut(
        can_send_all=user.is_admin,
        classes=[TargetClass(id=g.id, code=g.code, name=g.name) for g in service.allowed_classes(db, user)],
        people=[
            TargetPerson(id=p.id, username=p.username, full_name=p.full_name, class_ids=[g.id for g in p.classes])
            for p in service.allowed_people(db, user)
        ],
    )


@router.post("", status_code=201, dependencies=staff_only)
def send_notice(
    db: Db,
    user: CurrentUser,
    title: Annotated[Title, Form()],
    body: Annotated[Body, Form()],
    due_at: Annotated[AwareDatetime, Form()],
    urgent: Annotated[bool, Form()] = False,
    to_all: Annotated[bool, Form()] = False,
    class_ids: Annotated[list[int], Form()] = [],
    user_ids: Annotated[list[int], Form()] = [],
    file: Annotated[UploadFile | None, File()] = None,
) -> SentOut:
    """Gửi thông báo. Thiếu tiêu đề, yêu cầu, hạn hoặc người nhận thì không gửi."""
    due = due_at.astimezone(UTC).replace(tzinfo=None)
    if due <= service.utc_now():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Hạn hoàn thành phải ở sau thời điểm hiện tại")
    chosen, audience = service.choose_recipients(db, user, to_all, class_ids, user_ids)

    notice = Notice(sender_id=user.id, title=title, body=body, due_at=due, urgent=urgent, audience=audience)
    stored = store_upload(file.file, file.filename) if file else None  # kiểm tra tệp sau cùng, vì phải ghi ra đĩa
    if stored:
        # Trình duyệt chỉ gửi tên tệp, nhưng người gọi API trực tiếp có thể gửi cả đường dẫn
        notice.file_name = PurePosixPath(file.filename.replace("\\", "/")).name[-255:]
        notice.file_path, notice.file_sha256 = stored.relative_path, stored.sha256
    try:
        db.add(notice)
        db.flush()  # để có notice.id
        db.add_all(NoticeRecipient(notice_id=notice.id, user_id=person.id) for person in chosen)
        db.commit()
    except BaseException:
        db.rollback()
        if stored:
            storage.remove(stored.relative_path)
        raise
    return SentOut(**_base(notice), audience=audience, recipients=len(chosen), read=0, received=0, done=0)


@router.get("/sent", dependencies=staff_only)
def list_sent(db: Db, user: CurrentUser, page: Page = 1) -> SentPage:
    total = db.scalar(select(func.count()).where(Notice.sender_id == user.id))
    rows = db.execute(service.sent(user).limit(service.PAGE_SIZE).offset((page - 1) * service.PAGE_SIZE))
    items = [
        SentOut(**_base(notice), audience=notice.audience, recipients=count, read=read, received=received, done=done)
        for notice, count, read, received, done in rows
    ]
    return SentPage(items=items, total=total)


@router.get("/{notice_id}/recipients", dependencies=staff_only)
def list_recipients(notice_id: int, db: Db, user: CurrentUser) -> list[RecipientOut]:
    """Ai chưa đọc, ai chưa xong. Chỉ người gửi xem được."""
    return [
        RecipientOut(username=person.username, full_name=person.full_name, **_steps(recipient))
        for person, recipient in service.recipients(db, user, notice_id)
    ]
