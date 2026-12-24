"""API trạng thái xử lý tệp và xem văn bản từng trang. Người trình bày: Hải."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.modules.auth.deps import CurrentUser
from app.modules.auth.models import User
from app.modules.ingest import jobs, preview, service
from app.modules.library import storage
from app.modules.library.models import DocumentVersion, PageText
from app.modules.library.service import get_managed, get_visible

router = APIRouter(prefix="/ingest", tags=["ingest"])

Db = Annotated[Session, Depends(get_db)]


class StatusOut(BaseModel):
    status: str
    pages: int
    ocr_pages: int
    error: str | None


class PageOut(BaseModel):
    version_id: int
    document_id: int
    page_no: int
    total_pages: int
    text: str
    from_ocr: bool
    has_image: bool  # có ảnh trang giống bản gốc hay không


def _version(db: Session, user: User, version_id: int, manage: bool) -> DocumentVersion:
    """Quyền trên phiên bản đi theo quyền trên tài liệu chứa nó."""
    version = db.get(DocumentVersion, version_id)
    if version is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không tìm thấy tài liệu")
    (get_managed if manage else get_visible)(db, user, version.document_id)
    return version


@router.get("/versions/{version_id}/status", response_model=StatusOut)
def version_status(version_id: int, db: Db, user: CurrentUser):
    version = _version(db, user, version_id, manage=True)
    total, scanned = db.execute(
        select(func.count(), func.count().filter(PageText.from_ocr)).where(
            PageText.version_id == version_id
        )
    ).one()
    return StatusOut(status=version.status, pages=total, ocr_pages=scanned, error=version.error)


def _page(db: Session, version_id: int, page_no: int) -> tuple[PageText, int]:
    """Một trang và tổng số trang."""
    page = db.scalar(
        select(PageText).where(PageText.version_id == version_id, PageText.page_no == page_no)
    )
    if page is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Không có trang này, hoặc tệp chưa xử lý xong")
    return page, db.scalar(select(func.count()).where(PageText.version_id == version_id))


def _image_source(version: DocumentVersion, total: int) -> Path | None:
    """Tệp PDF để vẽ trang. Số trang phải khớp với văn bản, nếu không ảnh và chữ sẽ lệch trang nhau."""
    path = storage.preview_path(storage.full_path(version.file_path))
    return path if preview.count_pages(path) == total else None


@router.get("/versions/{version_id}/pages/{page_no}", response_model=PageOut)
def page_text(version_id: int, page_no: int, db: Db, user: CurrentUser):
    """Văn bản một trang. Người chỉ có quyền xem (không được tải) đọc tài liệu qua đây."""
    version = _version(db, user, version_id, manage=False)
    page, total = _page(db, version_id, page_no)
    return PageOut(
        version_id=version_id,
        document_id=version.document_id,
        page_no=page_no,
        total_pages=total,
        text=page.text,
        from_ocr=page.from_ocr,
        has_image=_image_source(version, total) is not None,
    )


@router.get("/versions/{version_id}/pages/{page_no}/image", response_class=Response)
def page_image(version_id: int, page_no: int, db: Db, user: CurrentUser):
    """Ảnh một trang, giống bản gốc. Quyền như xem văn bản."""
    version = _version(db, user, version_id, manage=False)
    page, total = _page(db, version_id, page_no)
    source = _image_source(version, total)
    if source is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tài liệu này chưa có ảnh trang, hãy xem ở dạng văn bản")
    image, media_type = preview.render_page(source, page_no, page.from_ocr)
    # Không cho trình duyệt lưu lại: máy dùng chung thì người sau có thể không có quyền xem
    return Response(image, media_type=media_type, headers={"Cache-Control": "no-store"})


@router.post("/versions/{version_id}/reprocess", status_code=202)
def reprocess(version_id: int, db: Db, user: CurrentUser) -> dict[str, str]:
    """Xử lý lại, ví dụ sau khi cài thêm Tesseract."""
    version = _version(db, user, version_id, manage=True)
    if not service.request_reprocess(db, version):
        raise HTTPException(status.HTTP_409_CONFLICT, "Tệp đang chờ hoặc đang được xử lý")
    jobs.enqueue(version_id)
    return {"status": "pending"}
