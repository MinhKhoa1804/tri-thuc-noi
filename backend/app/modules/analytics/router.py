"""API thống kê cho giảng viên và admin. Người trình bày: Khoa."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.contracts import Role
from app.core.db import get_db
from app.modules.analytics import service
from app.modules.analytics.topics import Topic
from app.modules.auth.deps import CurrentUser, require_role

router = APIRouter(
    prefix="/stats",
    tags=["analytics"],
    dependencies=[Depends(require_role(Role.LECTURER, Role.ADMIN))],
)

Db = Annotated[Session, Depends(get_db)]
Days = Annotated[int, Query(ge=1, le=365)]
Limit = Annotated[int, Query(ge=1, le=50)]


class DayCount(BaseModel):
    date: date
    count: int


class OverviewOut(BaseModel):
    visits_by_day: list[DayCount]
    documents: int
    questions: int
    unanswered_rate: float | None


class TopDocumentOut(BaseModel):
    document_id: int
    title: str
    views: int
    downloads: int


@router.get("/overview")
def overview(db: Db, days: Days = 30) -> OverviewOut:
    """Lượt truy cập theo ngày (giờ Việt Nam), số tài liệu, số câu hỏi, tỉ lệ chưa trả lời được."""
    return OverviewOut(**service.overview(db, days))


@router.get("/top-documents")
def top_documents(db: Db, user: CurrentUser, days: Days = 30, limit: Limit = 10) -> list[TopDocumentOut]:
    return [TopDocumentOut(**row) for row in service.top_documents(db, user, days, limit)]


@router.get("/top-topics")
def top_topics(
    db: Db, user: CurrentUser, days: Days = 30, limit: Limit = 20, course_id: int | None = None
) -> list[Topic]:
    """Chủ đề người dùng hỏi trợ lý nhiều nhất, gom theo cụm từ khoá chung."""
    return service.top_topics(db, user, days, limit, course_id)
