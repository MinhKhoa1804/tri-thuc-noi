"""Theo dõi trạng thái xử lý tệp và xem văn bản đã trích xuất. Phụ trách: Hải."""

from fastapi import APIRouter

from app.core.errors import not_implemented

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.get("/versions/{version_id}/status")
def version_status(version_id: int):
    """{status: pending|processing|ready|failed, pages: int, ocr_pages: int, error}"""
    raise not_implemented("Hải")


@router.get("/versions/{version_id}/pages/{page_no}")
def page_text(version_id: int, page_no: int):
    raise not_implemented("Hải")


@router.post("/versions/{version_id}/reprocess")
def reprocess(version_id: int):
    raise not_implemented("Hải")
