"""API trợ lý hỏi đáp và màn hình xem lại của giảng viên. Người trình bày: Đức Anh."""

from __future__ import annotations

import json
import logging
import threading
from collections.abc import Callable, Iterator
from queue import SimpleQueue
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy.orm import Session, sessionmaker

from app.contracts import Answer, Citation, Role
from app.core.db import get_db
from app.modules.analytics.service import log_access
from app.modules.auth.deps import CurrentUser, require_role
from app.modules.auth.models import User
from app.modules.library.schemas import UtcTime
from app.modules.rag import conversations, service, suggest
from app.modules.rag.embedding import EmbeddingUnavailable
from app.modules.rag.llm import LlmUnavailable
from app.modules.rag.models import QaLog

logger = logging.getLogger(__name__)

router = APIRouter(tags=["rag"])

Db = Annotated[Session, Depends(get_db)]
staff_only = [Depends(require_role(Role.LECTURER, Role.ADMIN))]

# Mỗi câu hỏi giữ một luồng của máy chủ tới khi LLM viết xong. Giới hạn số câu đang chờ để
# nhiều người hỏi cùng lúc không làm đứng cả phần thư viện và tìm kiếm.
_slots = threading.BoundedSemaphore(4)


# Người đang có câu chờ trả lời. Câu trả lời vẫn được viết tiếp khi người hỏi rời trang, nên nếu không giới hạn thì
# một người bấm hỏi rồi bỏ đi vài lần là chiếm hết chỗ của mọi người.
_asking: set[int] = set()
_asking_lock = threading.Lock()


def _take_slot(user_id: int) -> Callable[[], None]:
    """Giữ một chỗ cho người hỏi. Trả về hàm trả chỗ, người gọi phải gọi đúng một lần."""
    slots = _slots
    with _asking_lock:
        if user_id in _asking:
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                "Câu hỏi trước của bạn vẫn đang được trả lời, bạn đợi xong rồi hỏi tiếp",
            )
        if not slots.acquire(blocking=False):
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE, "Trợ lý đang trả lời nhiều người, bạn thử lại sau ít phút"
            )
        _asking.add(user_id)

    def release() -> None:
        with _asking_lock:
            _asking.discard(user_id)
        slots.release()

    return release


class AskIn(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
    course_id: int | None = None


class AskStreamIn(AskIn):
    conversation_id: int | None = None  # để trống thì mở cuộc trò chuyện mới


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    updated_at: UtcTime


class TurnOut(BaseModel):
    id: int
    course_id: int | None
    question: str
    answer: str | None  # null khi không còn quyền xem nguồn
    found: bool
    citations: list[Citation]
    created_at: UtcTime


class ConversationDetail(ConversationOut):
    turns: list[TurnOut]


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
    release = _take_slot(user.id)
    try:
        answer = service.ask(db, user, body.question, body.course_id)
    except (EmbeddingUnavailable, LlmUnavailable) as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc)) from exc
    finally:
        release()
    log_access(db, user, "ask", query=body.question)
    return answer


def _answer_in_background(
    sessions: sessionmaker[Session],
    user_id: int,
    body: AskStreamIn,
    release: Callable[[], None],
    events: SimpleQueue[dict | None],
) -> None:
    """Chạy ở luồng riêng: người hỏi rời trang giữa chừng thì câu trả lời vẫn được viết xong và lưu lại."""
    last = {"type": "error", "detail": "Trợ lý gặp lỗi khi trả lời, bạn thử lại sau"}
    try:
        with sessions() as db:
            user = db.get(User, user_id)
            last = service.ask_in_conversation(
                db, user, body.question, body.course_id, body.conversation_id, events.put
            )
            log_access(db, user, "ask", query=body.question)
    except (EmbeddingUnavailable, LlmUnavailable) as exc:
        last = {"type": "error", "detail": str(exc)}
    except Exception:
        logger.exception("Lỗi khi trả lời câu hỏi")
    finally:
        release()  # trước khi báo xong, để người hỏi gửi được câu tiếp theo ngay
        events.put(last)
        events.put(None)  # báo hết, nếu thiếu thì trình duyệt chờ mãi


def _lines(events: SimpleQueue[dict | None]) -> Iterator[str]:
    while (event := events.get()) is not None:
        yield json.dumps(event, ensure_ascii=False) + "\n"


@router.post("/ask/stream")
def ask_stream(db: Db, user: CurrentUser, body: AskStreamIn) -> StreamingResponse:
    """Như /ask nhưng gửi dần, mỗi dòng một JSON, và lưu vào lịch sử hội thoại. Xem docs/API_CONTRACT.md."""
    service.check_course(db, body.course_id)
    if body.conversation_id is not None:
        conversations.get(db, user, body.conversation_id)
    sessions = sessionmaker(bind=db.get_bind(), autoflush=False, expire_on_commit=False)
    db.commit()  # trả kết nối CSDL lại, vì yêu cầu này còn mở rất lâu
    release = _take_slot(user.id)
    events: SimpleQueue[dict | None] = SimpleQueue()
    worker = threading.Thread(
        target=_answer_in_background, args=(sessions, user.id, body, release, events), name="ask", daemon=True
    )
    try:
        worker.start()
    except RuntimeError:  # hệ điều hành không cho tạo thêm luồng
        release()
        raise
    return StreamingResponse(
        _lines(events), media_type="application/x-ndjson", headers={"Cache-Control": "no-store"}
    )


@router.get("/ask/suggestions")
def list_suggestions(db: Db, user: CurrentUser, course_id: int | None = None) -> list[str]:
    return suggest.suggest(db, user, course_id)


# ---------- Lịch sử hội thoại: mỗi người chỉ thấy của mình ----------


@router.get("/conversations")
def list_conversations(db: Db, user: CurrentUser) -> list[ConversationOut]:
    """50 cuộc trò chuyện gần nhất."""
    return [ConversationOut.model_validate(item) for item in conversations.list_mine(db, user)]


@router.get("/conversations/{conversation_id}")
def get_conversation(db: Db, user: CurrentUser, conversation_id: int) -> ConversationDetail:
    head = ConversationOut.model_validate(conversations.get(db, user, conversation_id))
    turns = [
        TurnOut(
            id=log.id,
            course_id=log.course_id,
            question=log.question,
            answer=log.answer if readable else None,
            found=log.found,
            citations=log.citations if readable else [],
            created_at=log.created_at,
        )
        for log, readable in service.visible_turns(db, user, conversation_id)
    ]
    return ConversationDetail(**head.model_dump(), turns=turns)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(db: Db, user: CurrentUser, conversation_id: int) -> None:
    """Xoá khỏi lịch sử của người dùng; nhật ký cho giảng viên xem lại vẫn còn."""
    conversations.delete(db, user, conversation_id)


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
