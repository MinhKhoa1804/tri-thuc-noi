"""API trợ lý hỏi đáp và màn hình xem lại của giảng viên. Người trình bày: Đức Anh."""

from __future__ import annotations

import threading
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, StringConstraints
from sqlalchemy.orm import Session

from app.contracts import Answer, Citation, Role
from app.core.db import get_db
from app.modules.analytics.service import log_access
from app.modules.auth.deps import CurrentUser, require_role
from app.modules.library.schemas import UtcTime
from app.modules.rag import service
from app.modules.rag.embedding import EmbeddingUnavailable
from app.modules.rag.llm import LlmUnavailable
from app.modules.rag.models import QaLog

router = APIRouter(tags=["rag"])

Db = Annotated[Session, Depends(get_db)]
staff_only = [Depends(require_role(Role.LECTURER, Role.ADMIN))]

# Mỗi câu hỏi giữ một luồng của máy chủ tới khi LLM viết xong. Giới hạn số câu đang chờ để
# nhiều người hỏi cùng lúc không làm đứng cả phần thư viện và tìm kiếm.
_slots = threading.BoundedSemaphore(4)


class AskIn(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    course_id: int | None = None


class FlagIn(BaseModel):
    flagged_wrong: bool
    note: Annotated[str, StringConstraints(max_length=2000)] | None = None
    corrected_answer: Annotated[str, StringConstraints(max_length=5000)] | None = None


class QaLogOut(BaseModel):
    id: int
    user_full_name: str
    course_id: int | None
    question: str
    answer: str
    found: bool
    citations: list[Citation]
    latency_ms: int
    flagged_wrong: bool
    flag_note: str | None
    corrected_answer: str | None
    created_at: UtcTime


class QaLogPage(BaseModel):
    items: list[QaLogOut]
    total: int


def _to_out(log: QaLog, full_name: str) -> QaLogOut:
    fields = {name: getattr(log, name) for name in QaLogOut.model_fields if name != "user_full_name"}
    return QaLogOut(user_full_name=full_name, **fields)


@router.post("/ask")
def ask(db: Db, user: CurrentUser, body: AskIn) -> Answer:
    """Trả lời kèm nguồn, chỉ từ tài liệu người hỏi được xem. Có thể mất hàng chục giây."""
    if not _slots.acquire(blocking=False):
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "Trợ lý đang trả lời nhiều người, bạn thử lại sau ít phút"
        )
    try:
        answer = service.ask(db, user, body.question, body.course_id)
    except (EmbeddingUnavailable, LlmUnavailable) as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    finally:
        _slots.release()
    log_access(db, user, "ask", query=body.question)
    return answer


@router.get("/qa-logs", dependencies=staff_only)
def list_qa_logs(
    db: Db,
    user: CurrentUser,
    course_id: int | None = None,
    flagged: bool | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> QaLogPage:
    """20 câu mỗi trang, mới nhất trước. Giảng viên chỉ thấy câu dẫn nguồn từ tài liệu mình được xem."""
    rows, total = service.list_logs(db, user, course_id, flagged, page)
    return QaLogPage(items=[_to_out(log, name) for log, name in rows], total=total)


@router.patch("/qa-logs/{log_id}", dependencies=staff_only)
def flag_answer(db: Db, user: CurrentUser, log_id: int, body: FlagIn) -> QaLogOut:
    changes = body.model_dump(exclude_unset=True)
    if "note" in changes:
        changes["flag_note"] = changes.pop("note")
    return _to_out(*service.flag(db, user, log_id, changes))
