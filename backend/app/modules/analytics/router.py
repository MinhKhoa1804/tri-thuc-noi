"""Thống kê. Phụ trách: Khoa."""

from fastapi import APIRouter

from app.core.errors import not_implemented

router = APIRouter(prefix="/stats", tags=["analytics"])


@router.get("/overview")
def overview(days: int = 30):
    """Lượt truy cập theo ngày, số tài liệu, số câu hỏi."""
    raise not_implemented("Khoa")


@router.get("/top-documents")
def top_documents(days: int = 30, limit: int = 10):
    raise not_implemented("Khoa")


@router.get("/top-topics")
def top_topics(days: int = 30, limit: int = 20, course_id: int | None = None):
    """Chủ đề học viên hỏi nhiều (gom cụm câu hỏi theo từ khoá/embedding)."""
    raise not_implemented("Khoa")
