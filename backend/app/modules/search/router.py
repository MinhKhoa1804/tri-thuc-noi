"""Tìm kiếm toàn văn. Phụ trách: Hưng."""

from fastapi import APIRouter

from app.core.errors import not_implemented

router = APIRouter(tags=["search"])


@router.get("/search")
def search(q: str, course_id: int | None = None, k: int = 10):
    """Trả list[SearchHit] (xem contracts.py), chỉ trong tài liệu được phép xem."""
    raise not_implemented("Hưng")
