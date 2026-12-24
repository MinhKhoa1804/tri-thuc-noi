"""Trợ lý hỏi đáp và màn hình xem lại của giảng viên. Phụ trách: Đức Anh."""

from fastapi import APIRouter
from pydantic import BaseModel

from app.core.errors import not_implemented

router = APIRouter(tags=["rag"])


class AskIn(BaseModel):
    question: str
    course_id: int | None = None


class FlagIn(BaseModel):
    flagged_wrong: bool
    note: str | None = None
    corrected_answer: str | None = None


@router.post("/ask")
def ask(body: AskIn):
    """Trả Answer (xem contracts.py)."""
    raise not_implemented("Đức Anh")


@router.get("/qa-logs")
def list_qa_logs(course_id: int | None = None, flagged: bool | None = None, page: int = 1):
    """Chỉ giảng viên/admin."""
    raise not_implemented("Đức Anh")


@router.patch("/qa-logs/{log_id}")
def flag_answer(log_id: int, body: FlagIn):
    raise not_implemented("Đức Anh")
