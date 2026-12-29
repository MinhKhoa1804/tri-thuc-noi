"""API bộ ôn tập: bản tóm tắt, thẻ ghi nhớ và câu trắc nghiệm. Người trình bày: Nguyễn Đức Anh."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.db import get_db
from app.modules.auth.deps import CurrentUser, require_role
from app.modules.auth.models import User
from app.modules.library.models import Document
from app.modules.library.schemas import ShortText, UtcTime
from app.modules.study import cards as algorithm
from app.modules.study import jobs, service
from app.modules.study.models import StudyCard, StudyPoint, StudySet

router = APIRouter(prefix="/study", tags=["study"])

Db = Annotated[Session, Depends(get_db)]
staff_only = [Depends(require_role(Role.LECTURER, Role.ADMIN))]


class ChapterRange(BaseModel):
    title: str
    page_from: int
    page_to: int


class OutlineOut(BaseModel):
    total_pages: int
    chapters: list[ChapterRange]


class SetIn(BaseModel):
    document_id: int
    title: ShortText
    page_from: int
    page_to: int
    target: Annotated[int, Field(ge=4, le=30)] = 12


class SetPatch(BaseModel):
    title: ShortText | None = None
    published: bool | None = None


class AttemptIn(BaseModel):
    card_ids: Annotated[list[int], Field(max_length=100)]
    answers: Annotated[list[Annotated[int, Field(ge=0, lt=algorithm.OPTIONS)]], Field(max_length=100)]


class AttemptOut(BaseModel):
    correct: int
    total: int


class SetOut(BaseModel):
    id: int
    title: str
    document_id: int
    document_title: str
    course_id: int
    version_id: int
    page_from: int
    page_to: int
    target: int
    card_count: int
    status: str
    error: str | None
    published: bool
    can_manage: bool
    created_at: UtcTime


class CardOut(BaseModel):
    id: int
    page_no: int
    term: str
    description: str


class PointOut(BaseModel):
    id: int
    page_no: int
    heading: str
    text: str


class QuestionOut(BaseModel):
    card_id: int
    page_no: int
    text: str
    options: list[str]
    correct: int


class SetDetail(SetOut):
    summary: list[PointOut]
    cards: list[CardOut]
    quiz: list[QuestionOut]


def _fields(user: User, study_set: StudySet, document: Document, count: int) -> dict:
    own = ("id", "title", "version_id", "page_from", "page_to", "target", "status", "error", "published", "created_at")
    return {name: getattr(study_set, name) for name in own} | {
        "document_id": document.id,
        "document_title": document.title,
        "course_id": document.course_id,
        "card_count": count,
        "can_manage": service.can_manage(user, study_set),
    }


def _detail(db: Session, user: User, set_id: int) -> SetDetail:
    study_set, document, count = service.get_set(db, user, set_id)
    db.refresh(study_set, ["cards", "points"])
    cards = [CardOut(id=c.id, page_no=c.page_no, term=c.term, description=c.description) for c in study_set.cards]
    quiz = service.quiz_of(study_set)
    return SetDetail(
        **_fields(user, study_set, document, count),
        summary=[PointOut(id=p.id, page_no=p.page_no, heading=p.heading, text=p.text) for p in study_set.points],
        cards=cards,
        quiz=[
            QuestionOut(
                card_id=cards[q.card].id, page_no=cards[q.card].page_no,
                text=q.text, options=q.options, correct=q.correct,
            )
            for q in quiz
        ],
    )  # fmt: skip


@router.get("/documents/{document_id}/outline", dependencies=staff_only)
def outline(document_id: int, db: Db, user: CurrentUser) -> OutlineOut:
    """Số trang và các chương nhận ra được, để giảng viên chọn phạm vi ôn tập."""
    pages = service.readable_pages(db, user, document_id)
    chapters = [ChapterRange(**vars(section)) for section in algorithm.find_chapters(pages)]
    return OutlineOut(total_pages=len(pages), chapters=chapters)


@router.get("/sets")
def list_sets(db: Db, user: CurrentUser) -> list[SetOut]:
    return [SetOut(**_fields(user, *row)) for row in service.list_sets(db, user)]


@router.post("/sets", status_code=202, dependencies=staff_only)
def create_set(body: SetIn, db: Db, user: CurrentUser) -> SetDetail:
    """Nhận yêu cầu và trả lời ngay; tóm tắt rồi tới thẻ được sinh dần ở luồng nền."""
    created = service.create(db, user, body.document_id, body.title, body.page_from, body.page_to, body.target)
    jobs.enqueue(created.id)
    return _detail(db, user, created.id)


@router.get("/sets/{set_id}")
def get_set(set_id: int, db: Db, user: CurrentUser) -> SetDetail:
    return _detail(db, user, set_id)


@router.post("/sets/{set_id}/attempts", status_code=201)
def submit_attempt(set_id: int, body: AttemptIn, db: Db, user: CurrentUser) -> AttemptOut:
    """Học viên làm hết phần trắc nghiệm thì gửi các lựa chọn lên để chấm và lưu."""
    attempt = service.save_attempt(db, user, set_id, body.card_ids, body.answers)
    return AttemptOut(correct=attempt.correct, total=attempt.total)


@router.patch("/sets/{set_id}", dependencies=staff_only)
def update_set(set_id: int, body: SetPatch, db: Db, user: CurrentUser) -> SetDetail:
    changes = body.model_dump(exclude_unset=True)
    if None in changes.values():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Tên và trạng thái công bố không được để trống")
    service.update_set(db, service.get_managed(db, user, set_id), changes)
    return _detail(db, user, set_id)


@router.delete("/sets/{set_id}", status_code=204, dependencies=staff_only)
def delete_set(set_id: int, db: Db, user: CurrentUser) -> None:
    service.delete_set(db, service.get_managed(db, user, set_id))


@router.delete("/sets/{set_id}/cards/{card_id}", status_code=204, dependencies=staff_only)
def delete_card(set_id: int, card_id: int, db: Db, user: CurrentUser) -> None:
    service.delete_item(db, service.get_managed(db, user, set_id), StudyCard, card_id)


@router.delete("/sets/{set_id}/points/{point_id}", status_code=204, dependencies=staff_only)
def delete_point(set_id: int, point_id: int, db: Db, user: CurrentUser) -> None:
    service.delete_item(db, service.get_managed(db, user, set_id), StudyPoint, point_id)
