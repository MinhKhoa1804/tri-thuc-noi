"""Tạo, sinh, duyệt và xem bộ ôn tập. Người trình bày: Nguyễn Đức Anh.

Quyền: xem được tài liệu thì xem được bộ ôn tập đã công bố của tài liệu đó. Bộ chưa công bố chỉ
người tạo và admin thấy, vì nội dung do mô hình sinh ra cần giảng viên duyệt trước.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterator
from datetime import datetime
from itertools import chain

from fastapi import HTTPException, status
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.contracts import Page, Role
from app.core.config import settings
from app.modules.auth.models import User
from app.modules.library.models import Document, DocumentVersion, PageText
from app.modules.library.permissions import allowed_version_ids, can_view_clause
from app.modules.library.service import get_visible
from app.modules.rag.chunking import chunk_pages
from app.modules.rag.llm import LlmUnavailable
from app.modules.study import cards as algorithm
from app.modules.study import summary
from app.modules.study.models import StudyAttempt, StudyCard, StudyPoint, StudySet

logger = logging.getLogger(__name__)

MAX_WAITING = 3  # số bộ mỗi người được chờ cùng lúc


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy bộ ôn tập")


def can_manage(user: User, study_set: StudySet) -> bool:
    return user.is_admin or study_set.created_by == user.id


# ---------- Xem ----------


def _visible(user: User):
    """(bộ ôn tập, tài liệu, số thẻ) mà người dùng được xem."""
    count = select(func.count()).where(StudyCard.set_id == StudySet.id).scalar_subquery()
    query = (
        select(StudySet, Document, count)
        .join(DocumentVersion, DocumentVersion.id == StudySet.version_id)
        .join(Document, Document.id == DocumentVersion.document_id)
        .where(can_view_clause(user))
    )
    if not user.is_admin:
        shared = StudySet.published & (StudySet.status == "ready")
        query = query.where(or_(shared, StudySet.created_by == user.id))
    return query


def list_sets(db: Session, user: User) -> list[tuple[StudySet, Document, int]]:
    return [tuple(row) for row in db.execute(_visible(user).order_by(StudySet.id.desc()))]


def get_set(db: Session, user: User, set_id: int) -> tuple[StudySet, Document, int]:
    row = db.execute(_visible(user).where(StudySet.id == set_id)).one_or_none()
    if row is None:
        raise _not_found()
    return tuple(row)


def get_managed(db: Session, user: User, set_id: int) -> StudySet:
    study_set = get_set(db, user, set_id)[0]
    if not can_manage(user, study_set):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ người tạo hoặc quản trị viên được thực hiện")
    return study_set


# ---------- Làm trắc nghiệm ----------


def quiz_of(study_set: StudySet) -> list[algorithm.Question]:
    """Câu trắc nghiệm ghép lại mỗi lần đọc, nên giảng viên xoá một thẻ sai là nó biến khỏi mọi đáp án."""
    cards = [algorithm.Card(card.page_no, card.term, card.description) for card in study_set.cards]
    return algorithm.build_quiz(cards, study_set.id)


def save_attempt(db: Session, user: User, set_id: int, card_ids: list[int], answers: list[int]) -> StudyAttempt:
    """Chấm và lưu một lần làm. Máy chủ tự chấm từ các lựa chọn, không nhận điểm do trình duyệt báo.

    `card_ids` là các thẻ của bộ lúc học viên mở bài. Khác với hiện tại thì câu hỏi đã đổi, không chấm được.
    """
    if user.role != Role.STUDENT.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Chỉ lưu kết quả của học viên")
    study_set = get_set(db, user, set_id)[0]
    if card_ids != [card.id for card in study_set.cards]:
        raise HTTPException(status.HTTP_409_CONFLICT, "Bộ ôn tập vừa được sửa. Hãy tải lại trang rồi làm lại")
    quiz = quiz_of(study_set)
    if not quiz or len(answers) != len(quiz):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Cần trả lời hết các câu trong bộ")
    correct = sum(pick == question.correct for pick, question in zip(answers, quiz, strict=True))
    attempt = StudyAttempt(set_id=set_id, user_id=user.id, correct=correct, total=len(quiz))
    db.add(attempt)
    db.commit()
    return attempt


# ---------- Tạo và duyệt ----------


def _pages(db: Session, version_id: int, first: int = 1, last: int | None = None) -> list[Page]:
    query = select(PageText).where(PageText.version_id == version_id, PageText.page_no >= first)
    if last is not None:
        query = query.where(PageText.page_no <= last)
    return [Page(p.version_id, p.page_no, p.text) for p in db.scalars(query.order_by(PageText.page_no))]


def readable_pages(db: Session, user: User, document_id: int) -> list[Page]:
    """Các trang của phiên bản mới nhất đã xử lý xong."""
    get_visible(db, user, document_id)
    version_id = db.scalar(
        select(DocumentVersion.id).where(
            DocumentVersion.document_id == document_id, DocumentVersion.id.in_(allowed_version_ids(db, user))
        )
    )
    pages = _pages(db, version_id) if version_id is not None else []
    if not pages:
        raise HTTPException(status.HTTP_409_CONFLICT, "Tài liệu chưa xử lý xong, hãy thử lại sau")
    return pages


def create(db: Session, user: User, document_id: int, title: str, first: int, last: int, target: int) -> StudySet:
    pages = readable_pages(db, user, document_id)
    if not 1 <= first <= last <= len(pages):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, f"Khoảng trang phải nằm trong 1 đến {len(pages)}"
        )
    waiting = select(func.count()).where(StudySet.created_by == user.id, StudySet.status == "pending")
    if db.scalar(waiting) >= MAX_WAITING:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Bạn đang có {MAX_WAITING} bộ chờ sinh, hãy đợi xong đã")
    study_set = StudySet(
        version_id=pages[0].version_id, title=title, page_from=first, page_to=last, target=target,
        created_by=user.id,
    )  # fmt: skip
    db.add(study_set)
    db.commit()
    return study_set


def update_set(db: Session, study_set: StudySet, changes: dict) -> None:
    if changes.get("published") and study_set.status != "ready":
        raise HTTPException(status.HTTP_409_CONFLICT, "Bộ ôn tập chưa sinh xong nên chưa công bố được")
    for name, value in changes.items():
        setattr(study_set, name, value)
    db.commit()


def delete_set(db: Session, study_set: StudySet) -> None:
    db.execute(delete(StudySet).where(StudySet.id == study_set.id))
    db.commit()


def delete_item(db: Session, study_set: StudySet, table: type[StudyCard | StudyPoint], item_id: int) -> None:
    """Xoá một thẻ, hoặc một ý của bản tóm tắt, mà giảng viên thấy không đạt."""
    removed = db.execute(delete(table).where(table.id == item_id, table.set_id == study_set.id))
    db.commit()
    if not removed.rowcount:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy nội dung cần xoá")


# ---------- Sinh ở luồng nền ----------


def unfinished_sets(db: Session) -> list[int]:
    return list(db.scalars(select(StudySet.id).where(StudySet.status == "pending").order_by(StudySet.id)))


def _still_waiting(db: Session, set_id: int, created_at: datetime | None) -> bool:
    """Bộ đang sinh có còn không? Gọi ngay TRƯỚC khi ghi, trong cùng giao dịch với việc ghi.

    Chỉ hỏi theo id là chưa đủ: SQLite cấp lại id của bộ vừa xoá cho bộ tạo sau, nên nội dung của bộ
    cũ có thể ghi nhầm vào bộ mới. Vì vậy so thêm thời điểm tạo.

    Dùng UPDATE (giữ nguyên giá trị) thay cho SELECT để giữ khoá ghi đến khi commit: không ai xoá
    hay tạo lại được bộ này ở giữa lúc kiểm tra và lúc ghi.
    """
    found = db.scalar(
        update(StudySet)
        .where(StudySet.id == set_id, StudySet.status == "pending")
        .values(status="pending")
        .returning(StudySet.created_at)
    )
    return found is not None and found == created_at


def generate(
    set_id: int, sessions: sessionmaker[Session], should_stop: Callable[[], bool] = lambda: False
) -> None:
    """Sinh trọn một bộ: tóm tắt trước, thẻ ghi nhớ sau. Không ném lỗi ra ngoài: mọi lỗi đều ghi vào
    trạng thái cho giảng viên thấy.
    """
    saved = False  # đã có gì dùng được chưa
    error = created_at = None
    try:
        with sessions() as db:
            study_set = db.get(StudySet, set_id)
            if study_set is None or study_set.status != "pending":
                return
            target, created_at = study_set.target, study_set.created_at
            pages = _pages(db, study_set.version_id, study_set.page_from, study_set.page_to)
            if not _still_waiting(db, set_id, created_at):
                return
            for table in (StudyPoint, StudyCard):  # phần dở dang của lần chạy trước
                db.execute(delete(table).where(table.set_id == set_id))
            db.commit()
        # Mỗi bước là một lần gọi LLM. Ghi ngay từng bước để giảng viên thấy tiến độ
        for rows in chain(_summary_steps(set_id, pages), _card_steps(set_id, pages, target)):
            with sessions() as db:
                if not _still_waiting(db, set_id, created_at):
                    return  # đã bị xoá
                db.add_all(rows)
                db.commit()
            saved = saved or bool(rows)
            if should_stop():
                return  # vẫn "pending": lần khởi động sau làm lại
    except LlmUnavailable as exc:
        error = str(exc)
    except Exception:
        logger.exception("Lỗi không lường trước khi sinh bộ ôn tập %s", set_id)
        error = "Lỗi hệ thống khi sinh bộ ôn tập"
    # Mô hình lỗi giữa chừng nhưng đã có tóm tắt hoặc thẻ thì vẫn dùng được phần đã sinh
    with sessions() as db:
        if not _still_waiting(db, set_id, created_at):
            return
        has_cards = db.scalar(select(StudyCard.id).where(StudyCard.set_id == set_id).limit(1)) is not None
        if not has_cards and error is None:
            error = "Không tìm thấy khái niệm nào để làm thẻ trong khoảng trang này, hãy thử khoảng trang khác"
        db.execute(
            update(StudySet).where(StudySet.id == set_id).values(status="ready" if saved else "failed", error=error)
        )
        db.commit()


def _summary_steps(set_id: int, pages: list[Page]) -> Iterator[list[StudyPoint]]:
    """Ý chính của từng mục trong chương."""
    for part in summary.split_parts(pages):
        yield [StudyPoint(set_id=set_id, heading=part.title, **vars(point)) for point in summary.summarize(part)]


def _card_steps(set_id: int, pages: list[Page], target: int) -> Iterator[list[StudyCard]]:
    """Thẻ mới rút được từ từng đoạn, dừng khi đủ `target` thẻ."""
    found: list[algorithm.Card] = []
    for chunk in algorithm.reading_plan(chunk_pages(pages, settings.chunk_size, 0), target):
        before = len(found)
        for card in algorithm.read_cards(chunk):
            if len(found) < target and not algorithm.is_repeated(card, found):
                found.append(card)
        yield [StudyCard(set_id=set_id, **vars(card)) for card in found[before:]]
        if len(found) >= target:
            return
