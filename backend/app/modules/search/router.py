"""API tìm kiếm toàn văn. Người trình bày: Hưng."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.contracts import SearchHit
from app.core.db import get_db
from app.modules.analytics.service import log_access
from app.modules.auth.deps import CurrentUser
from app.modules.search import service

router = APIRouter(tags=["search"])


@router.get("/search")
def search(
    db: Annotated[Session, Depends(get_db)],
    user: CurrentUser,
    q: Annotated[str, Query(max_length=200)],
    course_id: int | None = None,
    k: Annotated[int, Query(ge=1, le=50)] = 10,
) -> list[SearchHit]:
    """Các trang khớp nhất, chỉ trong tài liệu được phép xem. Truy vấn trống thì trả danh sách rỗng."""
    query = q.strip()
    if not query:
        return []
    hits = service.search(db, user, query, course_id, k)
    log_access(db, user, "search", query=query)
    return hits
